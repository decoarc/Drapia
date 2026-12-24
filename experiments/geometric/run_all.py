"""Roda todas as pessoas x peças de fixtures/ e monta outputs/comparativo.jpg."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from tryon import read_image

here = Path(__file__).parent
fx, out = here.parents[1] / "fixtures", here / "outputs"
people, garments = sorted((fx / "people").iterdir()), sorted((fx / "garments").iterdir())


def run(job):
    p, g = job
    o = out / f"{p.stem}__{g.stem}.jpg"
    o.unlink(missing_ok=True)
    r = subprocess.run([sys.executable, here / "tryon.py", p, g, o, "--debug"], capture_output=True)
    ok = r.returncode == 0 and o.exists()
    msg = r.stdout if ok else r.stderr[-600:]
    print("OK  " if ok else "ERRO", o.stem, msg.decode("utf8", "replace").strip().split(".jpg ")[-1], flush=True)
    return o if ok else None


def cell(path, h, w=None):
    i = read_image(path) if path else np.zeros((h, h, 3), np.uint8)
    s = min(h / i.shape[0], (w or 1e9) / i.shape[1])
    i = cv2.resize(i, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    c = np.full((h, w or i.shape[1], 3), 255, np.uint8)
    y, x = (h - i.shape[0]) // 2, (c.shape[1] - i.shape[1]) // 2
    c[y:y + i.shape[0], x:x + i.shape[1]] = i
    return c


jobs = [(p, g) for p in people for g in garments]
with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(run, jobs))
rows, n = [], len(garments)
W = 420
rows.append(np.hstack([np.full((200, W, 3), 255, np.uint8)] + [cell(g, 200, W) for g in garments]))
for i, p in enumerate(people):
    h = int(min(630, W * read_image(p).shape[0] / read_image(p).shape[1]))
    rows.append(np.hstack([cell(p, h, W)] + [cell(o, h, W) for o in res[i * n:i * n + n]]))
cv2.imencode(".jpg", np.vstack(rows))[1].tofile(out / "comparativo.jpg")
sys.exit(any(o is None for o in res))
