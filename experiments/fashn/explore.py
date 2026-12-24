"""Triagem: por que o FASHN abre a jaqueta e inventa uma camiseta? Carrega o modelo uma vez e varia uma coisa por vez."""
import os
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

from fashn_vton import TryOnPipeline

person = Image.open("fixtures/private/people/man-shorts.png").convert("RGB")
garment = Image.open("fixtures/private/garments/zara-jacket.png").convert("RGB")
composite = Image.open("experiments/geometric/outputs/private/jaqueta.jpg").convert("RGB")
steps = int(sys.argv[1]) if len(sys.argv) > 1 else 12
base = dict(person_image=person, garment_image=garment, category="tops", garment_photo_type="flat-lay",
            num_timesteps=steps, seed=42)
cases = {
    "semente 1": dict(seed=1),
    "semente 2": dict(seed=2),
    "fidelidade 3.0": dict(guidance_scale=3.0),
    "com mascara": dict(segmentation_free=False),
    "mascara + fid. 3.0": dict(segmentation_free=False, guidance_scale=3.0),
    "parte da montagem": dict(person_image=composite),
    "montagem, semente 1": dict(person_image=composite, seed=1),
}
pipe = TryOnPipeline(weights_dir=os.path.join(os.environ["LOCALAPPDATA"], "drapia", "fashn", "weights"))
out = Path("experiments/fashn/outputs/explore")
out.mkdir(parents=True, exist_ok=True)
cells = []
for name, kw in cases.items():
    t0 = time.perf_counter()
    im = pipe(**{**base, **kw}).images[0]
    print(f"{name}: {time.perf_counter() - t0:.0f} s", flush=True)
    im.save(out / (name.replace(" ", "_").replace(",", "") + ".png"))
    c = im.resize((round(im.width * 620 / im.height), 620))
    ImageDraw.Draw(c).text((6, 6), name, fill="red", font_size=22)
    cells.append(c)
W = max(c.width for c in cells)
sheet = Image.new("RGB", (W * 4, 1240), "white")
for n, c in enumerate(cells):
    sheet.paste(c, (n % 4 * W, n // 4 * 620))
sheet.save(out / "folha.jpg", quality=90)
