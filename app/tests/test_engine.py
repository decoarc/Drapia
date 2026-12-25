import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parents[1]))
import engine  # noqa: E402
from compose import L, UserError  # noqa: E402

PERSON, FLAT, WORN, HEADLESS, NO_TOP = 10, 20, 30, 40, 50  # o tom da foto diz ao analisador falso o que ela mostra


class FakePipe:
    """Troca só os modelos de IA; recorte, colagem e escolha das versões são os reais."""

    def __init__(self):
        self.calls = []
        self.hp_model = SimpleNamespace(predict=self.parse)

    def parse(self, img):
        h, w = img.shape[:2]
        lab, kind = np.zeros((h, w), np.uint8), img[0, 0, 0]
        box = lambda y0, y1, x0, x1, n: lab.__setitem__(
            (slice(int(y0 * h), int(y1 * h)), slice(int(x0 * w), int(x1 * w))), L[n])
        if kind != NO_TOP:
            box(.3, .7, .3, .7, "top")
        if kind != FLAT:
            box(.35, .7, .2, .3, "arms")
            box(.7, .75, .2, .3, "hands")
        if kind not in (FLAT, HEADLESS):
            box(.1, .28, .4, .6, "face")
        return lab

    def __call__(self, **k):
        self.calls.append(k)
        return SimpleNamespace(images=[Image.new("RGB", (60, 80), (PERSON,) * 3)])


def photo(kind):
    return np.full((400, 300, 3), kind, np.uint8)


def run(kind, monkeypatch, quality="preview", mode=None):
    mask = np.zeros((400, 300), np.uint8)
    mask[100:300, 80:220] = 1
    monkeypatch.setattr(engine, "cut_garment", lambda img, s: mask)
    e = engine.FashnEngine()
    e.pipe, e.cutter = FakePipe(), None
    out = e.run(photo(PERSON), photo(kind), quality, 7, lambda *a: None, lambda: False, mode)
    return out, e.pipe.calls


def test_peca_sozinha_gera_uma_versao(monkeypatch):
    out, calls = run(FLAT, monkeypatch)
    assert [m["mode"] for _, m in out] == [None]
    assert calls[0]["garment_photo_type"] == "flat-lay"


@pytest.mark.parametrize("kind", [WORN, HEADLESS])
def test_peca_vestida_gera_duas_versoes(monkeypatch, kind):
    out, calls = run(kind, monkeypatch)
    assert [m["mode"] for _, m in out] == ["direto", "guiado"]
    assert {c["garment_photo_type"] for c in calls} == {"model"}
    direct, guided = (np.array(c["person_image"]) for c in calls)
    assert (direct == PERSON).all() and (guided != PERSON).any()  # só a guiada recebe a peça colada


def test_final_repete_so_a_versao_escolhida(monkeypatch):
    out, calls = run(WORN, monkeypatch, "final", "guiado")
    assert [m["mode"] for _, m in out] == ["guiado"] and len(calls) == 1


def test_modelo_sem_peca_de_cima(monkeypatch):
    with pytest.raises(UserError, match="peça de cima"):
        run(NO_TOP, monkeypatch)
