"""Teste descartável do B4: peça fotografada vestida em alguém. Uso: python worn.py SAIDA PESSOA:PECA [...]

direto = foto inteira da peça, sem guia. guiado = peça segmentada e colada na pessoa antes de gerar.
"""
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

os.environ["HF_HOME"] = os.environ["LOCALAPPDATA"] + r"\drapia\hf"
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(Path(__file__).parents[2] / "app"))
from compose import covered_arms, has, invented, on_white, paste, restore  # noqa: E402
from engine import FashnEngine  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
load = lambda p: np.array(ImageOps.exif_transpose(Image.open(p)).convert("RGB"))
fit = lambda i, h=864: cv2.resize(i, (round(i.shape[1] * h / i.shape[0]), h), interpolation=cv2.INTER_AREA)
e = FashnEngine()
e.load()
for pair in sys.argv[2:]:
    a, b = pair.split("=")
    person, garment = fit(load(a)), fit(load(b))
    labels, worn = e._parse(person), e._parse(garment)
    n, lab, st, _ = cv2.connectedComponentsWithStats(has(worn, "top", "dress", "scarf").astype(np.uint8))
    mask = (lab == 1 + st[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)
    cut = on_white(garment, mask)
    row = [person, garment, cut]
    for name, start in (("direto", person), ("guiado", paste(person, labels, cut, mask))):
        t = time.time()
        raw = np.array(e.pipe(person_image=Image.fromarray(start), garment_image=Image.fromarray(garment), category="tops",
                              garment_photo_type="model", num_timesteps=12, seed=42).images[0])
        size, rl = raw.shape[1::-1], e._parse(raw)
        small = cv2.resize(labels, size, interpolation=cv2.INTER_NEAREST)
        final = restore(cv2.resize(person, size, interpolation=cv2.INTER_AREA), small, raw, rl)
        print(f"B4 {Path(a).stem} + {Path(b).stem} {name}: {time.time() - t:.0f}s inventado={invented(raw, rl, cut, mask):.3f} "
              f"braco={covered_arms(small, rl, mask):.2f}", flush=True)
        row.append(final)
    Image.fromarray(np.hstack([fit(i) for i in row])).save(out / f"{Path(a).stem}__{Path(b).stem}.jpg", quality=92)
