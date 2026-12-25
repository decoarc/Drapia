import io
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, str(Path(__file__).parents[1]))
from compose import UserError  # noqa: E402
from engine import Cancelled  # noqa: E402
from server import create_app  # noqa: E402


class FakeEngine:
    error = None
    block = None
    unloads = 0
    modes = (None,)

    def unload(self):
        self.unloads += 1

    def run(self, person, garment, quality, seed, progress, cancelled, mode=None):
        progress("Gerando", .5)
        if self.error:
            raise self.error
        while self.block and not self.block.is_set():
            if cancelled():
                raise Cancelled
            time.sleep(.01)
        self.seen, self.mode = (person.shape, garment.shape, quality, seed), mode
        return [(np.zeros((50, 40, 3), np.uint8), {"seed": seed or 5, "invented": 0, "warning": False, "mode": m})
                for m in ([mode] if mode else self.modes)]


@pytest.fixture
def ctx(tmp_path):
    e = FakeEngine()
    return TestClient(create_app(e, tmp_path), base_url="http://127.0.0.1:8420"), e, tmp_path / "data" / "results"


def png(size=(300, 400), mode="RGB", color=(200, 10, 10)):
    b = io.BytesIO()
    Image.new(mode, size, color).save(b, "PNG")
    return b.getvalue()


def send(c, person=None, garment=None, **data):
    return c.post("/api/jobs", data=data, files={"person": ("p.png", person or png()), "garment": ("g.png", garment or png())})


def wait(c, jid):
    for _ in range(300):
        j = c.get(f"/api/jobs/{jid}").json()
        if j["state"] not in ("queued", "running"):
            return j
        time.sleep(.01)
    raise AssertionError("não terminou")


def test_fluxo_completo(ctx):
    c, e, d = ctx
    jid = send(c).json()["id"]
    assert wait(c, jid)["state"] == "done"
    assert [r["id"] for r in c.get("/api/results").json()] == [jid]
    assert c.get(f"/api/results/{jid}/result").headers["content-type"] == "image/png"
    # versão final reaproveita as fotos guardadas e a semente
    j2 = c.post("/api/jobs", data={"source": jid, "quality": "final", "seed": 5}).json()["id"]
    assert wait(c, j2)["state"] == "done" and e.seen[2:] == ("final", 5)
    assert c.delete(f"/api/results/{jid}").status_code == 200
    assert not (d / jid).exists() and (d / j2).exists()


def test_duas_versoes(ctx):
    c, e, d = ctx
    e.modes = "direto", "guiado"
    jid = send(c).json()["id"]
    first = wait(c, jid)["result"]
    a, b = sorted(c.get("/api/results").json(), key=lambda m: m["mode"])
    assert first == a and a["id"] == jid and a["pair"] == b["pair"]
    assert c.get(f"/api/results/{b['id']}/person").status_code == 200
    # a final segue a versão escolhida; excluir uma não apaga a outra
    j2 = c.post("/api/jobs", data={"source": b["id"], "quality": "final", "seed": 5}).json()["id"]
    assert wait(c, j2)["result"]["mode"] == e.mode == "guiado"
    # outra prévia volta a gerar as duas
    j3 = c.post("/api/jobs", data={"source": b["id"], "quality": "preview"}).json()["id"]
    wait(c, j3)
    assert e.mode is None
    c.delete(f"/api/results/{jid}")
    assert c.get(f"/api/results/{b['id']}/result").status_code == 200


def test_trocar_a_peca_ignora_a_versao_anterior(ctx):
    c, e, _ = ctx
    e.modes = "direto", "guiado"
    jid = send(c).json()["id"]
    wait(c, jid)
    j2 = c.post("/api/jobs", data={"source": jid, "quality": "final"}, files={"garment": ("g.png", png())}).json()["id"]
    wait(c, j2)
    assert e.mode is None


def test_recusa_outros_sites(ctx):
    c, *_ = ctx
    assert c.get("/", headers={"host": "malicioso.com"}).status_code == 403
    assert c.post("/api/jobs", headers={"origin": "https://malicioso.com"}).status_code == 403
    assert c.get("/api/results", headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert c.get("/").status_code == 200
    link = {"sec-fetch-site": "cross-site", "sec-fetch-mode": "navigate"}
    assert c.get("/", headers=link).status_code == 200
    assert c.get("/api/results", headers=link).status_code == 403


def test_entradas_invalidas(ctx):
    c, _, d = ctx
    assert send(c, person=b"nao sou imagem").status_code == 415
    assert send(c, person=png((50, 50))).status_code == 422
    assert send(c, garment=b"\0" * (25 * 1024 * 1024 + 1)).status_code == 413
    assert send(c, quality="ultra").status_code == 422
    assert c.post("/api/jobs", files={"person": ("p.png", png())}).status_code == 422
    assert c.get("/api/results/..%2F..%2Fx/result").status_code == 404
    assert c.delete("/api/results/" + "a" * 32).status_code == 404
    assert list(d.iterdir()) == []


def test_transparencia_vira_branco(ctx):
    c, _, d = ctx
    jid = send(c, garment=png(mode="RGBA", color=(0, 0, 0, 0))).json()["id"]
    wait(c, jid)
    assert Image.open(d / jid / "garment.png").getpixel((5, 5)) == (255, 255, 255)


@pytest.mark.parametrize("error,text", [(UserError("Use outra foto."), "Use outra foto."),
                                        (RuntimeError("CUDA out of memory"), "memória"), (RuntimeError("x"), "falhou")])
def test_erro_limpa_fotos(ctx, error, text):
    c, e, d = ctx
    e.error = error
    j = wait(c, send(c).json()["id"])
    assert j["state"] == "error" and text in j["text"]
    time.sleep(.05)
    assert list(d.iterdir()) == []


def test_cancelar(ctx):
    c, e, d = ctx
    e.block = threading.Event()
    a, b = send(c).json()["id"], send(c).json()["id"]
    c.post(f"/api/jobs/{b}/cancel")
    c.post(f"/api/jobs/{a}/cancel")
    assert wait(c, a)["state"] == wait(c, b)["state"] == "cancelled"


def test_libera_modelos_quando_ocioso(tmp_path):
    e = FakeEngine()
    c = TestClient(create_app(e, tmp_path, idle=.2), base_url="http://127.0.0.1:8420")
    time.sleep(.5)
    assert e.unloads == 0  # nada foi carregado ainda
    e.block = threading.Event()
    jid = send(c).json()["id"]
    time.sleep(.5)
    assert e.unloads == 0  # nunca durante uma geração
    e.block.set()
    assert wait(c, jid)["state"] == "done"
    time.sleep(.7)
    assert e.unloads == 1  # uma vez só, não a cada intervalo
    assert wait(c, send(c).json()["id"])["state"] == "done"  # volta a funcionar
