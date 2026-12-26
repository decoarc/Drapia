"""Peças e fotos salvas. Cada item é uma pasta com a imagem e um meta.json."""
import filecmp
import io
import json
import os
import re
import shutil
import time
import uuid

ID = re.compile(r"[0-9a-f]{32}")
TYPES = ("Camiseta", "Camisa", "Blusa", "Moletom", "Jaqueta", "Outra peça de cima")


def encode(img, file):
    """Os mesmos pixels sempre geram os mesmos bytes: é assim que se sabe quais provas usaram uma foto."""
    b = io.BytesIO()
    img.save(b, "JPEG", quality=95) if file.endswith(".jpg") else img.save(b, "PNG")
    return b.getvalue()


def clean(root):
    """Cria a pasta e apaga sobras de gravações interrompidas (sem meta.json)."""
    root.mkdir(parents=True, exist_ok=True)
    for old in root.iterdir():
        if old.is_dir() and ID.fullmatch(old.name) and not (old / "meta.json").exists():
            shutil.rmtree(old, ignore_errors=True)


def replace(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


class Shelf:
    def __init__(self, root, file):
        self.root, self.file = root, file
        clean(root)

    def folder(self, iid):
        d = self.root / iid
        return d if ID.fullmatch(iid) and (d / "meta.json").exists() else None

    def list(self):
        metas = [json.loads(p.read_text("utf8")) for p in self.root.glob("*/meta.json")]
        return sorted(metas, key=lambda m: -m["created"])

    def add(self, img, fields):
        iid, now = uuid.uuid4().hex, time.time()
        (self.root / iid).mkdir()
        (self.root / iid / self.file).write_bytes(encode(img, self.file))
        return self._write(iid, {"id": iid, "created": now, "updated": now} | fields)

    def edit(self, iid, img, fields):
        d = self.folder(iid)
        if img:
            replace(d / self.file, encode(img, self.file))
        old = json.loads((d / "meta.json").read_text("utf8"))
        return self._write(iid, old | fields | {"updated": time.time()})

    def _write(self, iid, meta):
        replace(self.root / iid / "meta.json", json.dumps(meta).encode())
        return meta

    def used_in(self, iid, results):
        """Pastas de provas, prontas ou em andamento, feitas com esta mesma foto."""
        mine = self.folder(iid) / self.file
        return [p.parent for p in results.glob("*/" + self.file) if filecmp.cmp(mine, p, shallow=False)]
