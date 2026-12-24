"""Fase 0: roda o FASHN VTON 1.5 e mede tempo e memória de vídeo.

Uso: python run.py SAIDA_DIR PESSOA PECA CATEGORIA TIPO [--seeds 42,7] [--steps 30]
CATEGORIA: tops | bottoms | one-pieces.  TIPO: flat-lay (peça sozinha) | model (peça vestida)
"""
import argparse
import os
import time
from pathlib import Path

import torch
from PIL import Image, ImageOps

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("person")
ap.add_argument("garment")
ap.add_argument("category")
ap.add_argument("kind")
ap.add_argument("--seeds", default="42")
ap.add_argument("--steps", type=int, default=30)
a = ap.parse_args()

from fashn_vton import TryOnPipeline  # noqa: E402

load = lambda p: ImageOps.exif_transpose(Image.open(p)).convert("RGB")
t0 = time.perf_counter()
pipe = TryOnPipeline(weights_dir=os.path.join(os.environ["LOCALAPPDATA"], "drapia", "fashn", "weights"))
print(f"carregar: {time.perf_counter() - t0:.1f} s", flush=True)
person, garment = load(a.person), load(a.garment)
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
results = []
for seed in map(int, a.seeds.split(",")):
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    r = pipe(person_image=person, garment_image=garment, category=a.category, garment_photo_type=a.kind,
             num_timesteps=a.steps, seed=seed).images[0]
    free, total = torch.cuda.mem_get_info()
    print(f"semente {seed}: {time.perf_counter() - t0:.1f} s | pico PyTorch {torch.cuda.max_memory_reserved() / 1e9:.2f} GB"
          f" | placa em uso {(total - free) / 1e9:.2f} GB | {r.size}", flush=True)
    r.save(out / f"{Path(a.person).stem}__{Path(a.garment).stem}__s{seed}.png")
    results.append(r)
h = 1000
fit = lambda i: i.resize((round(i.width * h / i.height), h), Image.LANCZOS)
row = [fit(i) for i in (person, garment, *results)]
sheet = Image.new("RGB", (sum(i.width for i in row), h))
x = 0
for i in row:
    sheet.paste(i, (x, 0))
    x += i.width
sheet.save(out / f"{Path(a.person).stem}__{Path(a.garment).stem}__comparativo.jpg", quality=92)
