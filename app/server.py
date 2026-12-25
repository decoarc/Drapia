"""Drapia: servidor local. Rode com `python app/server.py` e abra http://127.0.0.1:8420"""
import io
import json
import logging
import os
import queue
import re
import shutil
import sys
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).parent))

HOME = Path(os.environ.get("DRAPIA_HOME") or Path(os.environ["LOCALAPPDATA"]) / "drapia")
os.environ.setdefault("HF_HOME", str(HOME / "hf"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")  # nenhum acesso à rede em uso normal
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import numpy as np  # noqa: E402
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from PIL import Image, ImageOps, UnidentifiedImageError  # noqa: E402

from compose import UserError  # noqa: E402
from engine import Cancelled, FashnEngine  # noqa: E402

PORT = 8420
IDLE = 5 * 60  # segundos sem provas até liberar os modelos
MAX_BYTES = 25 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 60_000_000
ID = re.compile(r"[0-9a-f]{32}")
FILES = {"person": "person.jpg", "garment": "garment.png", "result": "result.png"}
log = logging.getLogger("drapia")


def read_upload(up, what):
    data = up.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, f"A imagem da {what} passa de 25 MB.")
    try:
        img = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):  # transparência vira fundo branco
            img = img.convert("RGBA")
            img = Image.alpha_composite(Image.new("RGBA", img.size, "white"), img)
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(415, f"Não consegui abrir a imagem da {what}. Use JPG, PNG ou WebP.")
    if min(img.size) < 200:
        raise HTTPException(422, f"A imagem da {what} é pequena demais. Use pelo menos 200 pixels de lado.")
    img.thumbnail((2400, 2400))
    return img


def create_app(engine=None, home=HOME, idle=IDLE):
    results = Path(home) / "data" / "results"
    results.mkdir(parents=True, exist_ok=True)
    for old in results.iterdir():  # sobras de gerações interrompidas
        if old.is_dir() and ID.fullmatch(old.name) and not (old / "meta.json").exists():
            shutil.rmtree(old, ignore_errors=True)
    engine = engine or FashnEngine()
    jobs, pending = {}, queue.Queue()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    def folder(rid):
        if not ID.fullmatch(rid) or not (results / rid / "meta.json").exists():
            raise HTTPException(404, "Resultado não encontrado.")
        return results / rid

    def work():
        loaded = False
        while True:
            try:
                jid = pending.get(timeout=idle if loaded else None)
            except queue.Empty:
                loaded = False
                try:
                    engine.unload()
                except Exception:
                    log.exception("falha ao liberar os modelos")
                continue
            loaded = True
            job, d = jobs[jid], results / jid
            try:
                if job["cancel"]:
                    raise Cancelled
                job["state"] = "running"
                load = lambda k: np.array(Image.open(d / FILES[k]).convert("RGB"))

                def progress(text, value):
                    job.update(text=text, progress=round(value, 3))

                t0 = time.perf_counter()
                made = engine.run(load("person"), load("garment"), job["quality"], job["seed"], progress,
                                  lambda: job["cancel"], job["mode"])
                seconds, metas = round(time.perf_counter() - t0, 1), []
                for n, (img, meta) in enumerate(made):  # cada versão tem pasta própria, para excluir uma sem perder a outra
                    rid = uuid.uuid4().hex if n else jid
                    if n:
                        (results / rid).mkdir()
                        for k in ("person", "garment"):
                            shutil.copyfile(d / FILES[k], results / rid / FILES[k])
                    Image.fromarray(img).save(results / rid / FILES["result"])
                    metas.append(meta | {"id": rid, "pair": jid, "quality": job["quality"], "created": time.time(),
                                         "seconds": seconds})
                for meta in metas:
                    (results / meta["id"] / "meta.json").write_text(json.dumps(meta), "utf8")
                job.update(state="done", progress=1, result=metas[0])
            except Cancelled:
                job.update(state="cancelled", text="Cancelado")
            except UserError as e:
                job.update(state="error", text=str(e))
            except Exception as e:
                log.exception("falha na geração")
                memory = "out of memory" in str(e).lower()
                job.update(state="error", text="Faltou memória na placa de vídeo. Feche jogos ou outros programas que "
                           "a usam e tente de novo." if memory else "A geração falhou. O detalhe está no terminal.")
            if job["state"] != "done":
                shutil.rmtree(d, ignore_errors=True)

    threading.Thread(target=work, daemon=True).start()

    @app.middleware("http")
    async def local_only(req: Request, call_next):
        """Só aceita a própria página: barra outros sites abertos no navegador (CSRF e DNS rebinding)."""
        host = urlsplit("//" + req.headers.get("host", "")).hostname
        origin = req.headers.get("origin")
        # abrir a página por um link externo é permitido: ela não expõe nem altera nada sozinha
        opening = req.method == "GET" and req.url.path == "/" and req.headers.get("sec-fetch-mode") == "navigate"
        if host not in ("127.0.0.1", "localhost") or (origin and urlsplit(origin).netloc != req.headers["host"]) \
                or (req.headers.get("sec-fetch-site") == "cross-site" and not opening):
            return JSONResponse({"detail": "Acesso recusado."}, 403)
        r = await call_next(req)
        r.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.get("/")
    def index():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @app.get("/static/{name}")
    def static(name: str):
        if name not in ("app.js", "app.css"):
            raise HTTPException(404)
        return FileResponse(Path(__file__).parent / "static" / name)

    @app.post("/api/jobs")
    def create(quality: str = Form("preview"), source: str = Form(""), seed: int | None = Form(None),
               person: UploadFile | None = File(None), garment: UploadFile | None = File(None)):
        if quality not in ("preview", "final"):
            raise HTTPException(422, "Qualidade inválida.")
        if seed is not None and not 0 <= seed < 2**31:
            raise HTTPException(422, "Semente inválida.")
        images = {}
        src = folder(source) if source else None
        mode = None
        if src and quality == "final" and not garment:  # a final repete a versão que a pessoa escolheu
            mode = json.loads((src / "meta.json").read_text("utf8")).get("mode")
        for key, up, what in (("person", person, "pessoa"), ("garment", garment, "peça")):
            if up:
                images[key] = read_upload(up, what)
            elif src:
                images[key] = Image.open(src / FILES[key]).convert("RGB")
            else:
                raise HTTPException(422, f"Falta a foto da {what}.")
        jid = uuid.uuid4().hex
        (results / jid).mkdir()
        images["person"].save(results / jid / FILES["person"], quality=95)
        images["garment"].save(results / jid / FILES["garment"])
        jobs[jid] = dict(state="queued", text="Na fila", progress=0, quality=quality, seed=seed, mode=mode,
                         cancel=False)
        pending.put(jid)
        return {"id": jid}

    @app.get("/api/jobs/{jid}")
    def status(jid: str):
        if jid not in jobs:
            raise HTTPException(404, "Geração não encontrada.")
        return {k: v for k, v in jobs[jid].items() if k not in ("cancel", "seed", "mode")}

    @app.post("/api/jobs/{jid}/cancel")
    def cancel(jid: str):
        if jid not in jobs:
            raise HTTPException(404, "Geração não encontrada.")
        jobs[jid]["cancel"] = True
        return {"ok": True}

    @app.get("/api/results")
    def listing():
        metas = [json.loads(p.read_text("utf8")) for p in results.glob("*/meta.json")]
        return sorted(metas, key=lambda m: -m["created"])

    @app.get("/api/results/{rid}/{kind}")
    def image(rid: str, kind: str):
        if kind not in FILES:
            raise HTTPException(404)
        return FileResponse(folder(rid) / FILES[kind])

    @app.delete("/api/results/{rid}")
    def delete(rid: str):
        shutil.rmtree(folder(rid))
        return {"ok": True}

    return app


if __name__ == "__main__":
    import uvicorn

    print(f"\nDrapia aberto em http://127.0.0.1:{PORT}  (Ctrl+C para fechar)\n", flush=True)
    uvicorn.run(create_app(), host="127.0.0.1", port=PORT, log_level="warning")
