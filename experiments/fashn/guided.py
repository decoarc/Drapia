"""Provador guiado: cola a peça de forma simples e automática sobre a pessoa, deixa o FASHN redesenhar e
devolve os pixels originais fora da região da peça. Evita que o modelo invente roupa por baixo.

Só parte de cima, com foto da peça sozinha em fundo liso.
Uso: python guided.py SAIDA_DIR PESSOA PECA [--seeds 1,2,3,4] [--steps 12]
"""
import argparse
import os
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from fashn_human_parser import LABELS_TO_IDS as L
from PIL import Image, ImageDraw, ImageOps

U2NET = Path(__file__).parents[1] / "geometric" / "weights" / "u2netp.onnx"


def cut_garment(img):
    """Máscara da peça: u2netp refinado por GrabCut."""
    s = ort.InferenceSession(str(U2NET), providers=["CPUExecutionProvider"])
    x = cv2.resize(img, (320, 320)).astype(np.float32)
    x = (x / max(x.max(), 1) - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    p = cv2.resize((y - y.min()) / (np.ptp(y) + 1e-6), img.shape[1::-1])
    gc = np.select([p > .95, p > .5, p < .03], [cv2.GC_FGD, cv2.GC_PR_FGD, cv2.GC_BGD], cv2.GC_PR_BGD).astype(np.uint8)
    cv2.grabCut(img[..., ::-1].copy(), gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    m = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    return (lab == 1 + st[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)


def has(labels, *names):
    return np.isin(labels, [L[n] for n in names])


def paste(person, labels, garment, mask):
    """Cola a peça inteira: largura pelos braços e tronco, topo no queixo, rosto e cabelo na frente."""
    ys, xs = np.nonzero(mask)
    g = garment[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m = cv2.erode(np.pad(m, 1), np.ones((3, 3), np.uint8))[1:-1, 1:-1]
    upper = has(labels, "torso", "arms", "top", "dress", "scarf")
    ux = np.nonzero(upper.any(0))[0]
    chin = np.nonzero(has(labels, "face").any(1))[0].max()
    w = int(1.15 * np.ptp(ux))
    h = int(.9 * w * g.shape[0] / g.shape[1])
    x0, y0 = int((ux.min() + ux.max()) / 2 - w / 2), int(chin - .02 * h)
    M = np.float32([[w / g.shape[1], 0, x0], [0, h / g.shape[0], y0]])
    size = person.shape[1::-1]
    col = cv2.warpAffine(g, M, size, flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    a = (cv2.warpAffine(m, M, size, flags=cv2.INTER_NEAREST) > 0)
    # só dentro da silhueta: preserva a pose dos braços e das mãos
    k = max(3, person.shape[0] // 70) | 1
    head = has(labels, "face", "hair", "hands", "jewelry")
    arms = has(labels, "arms")
    near = cv2.dilate(upper.astype(np.uint8), np.ones((k, k), np.uint8)) > 0
    lower = has(labels, "pants", "skirt", "belt")
    hem = y0 + h * hem_ratio(m)
    rows = np.arange(size[1])[:, None]
    put = a & (near | (lower & (rows < hem))) & ~head
    # braço fora da colagem: pinta com a cor da peça, mantendo a luz do próprio braço
    base = np.median(g[m > 0], 0)
    light = cv2.cvtColor(person, cv2.COLOR_RGB2GRAY).astype(np.float32)
    light = np.clip(light / max(np.median(light[arms]) if arms.any() else 128, 1), .5, 1.3)[..., None]
    out = person.astype(np.float32)
    sleeve = cv2.dilate(arms.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool) & ~head & ~lower
    if long_sleeve(m):
        out[sleeve] = (base * light)[sleeve]
        put &= ~arms
    out[put] = col[put]
    # acima da gola, no pescoço, continua a pele
    return np.clip(out, 0, 255).astype(np.uint8)


def hem_ratio(m):
    """Altura da barra no centro da peça (mangas penduradas podem descer mais que ela)."""
    c = m[:, int(m.shape[1] * .42):int(m.shape[1] * .58)]
    return np.nonzero(c.mean(1) > .5)[0].max() / m.shape[0]


def long_sleeve(m):
    """Manga longa: a peça ainda é larga (mangas) perto da altura da barra."""
    y = int(m.shape[0] * hem_ratio(m) * .85)
    return m[y].mean() > .8


def invented(result, out_labels, garment, mask):
    """Fração da roupa gerada cuja cor não existe na peça enviada."""
    lab = lambda i: cv2.cvtColor(i, cv2.COLOR_RGB2LAB).astype(np.float32)[..., 1:]
    px = lab(garment)[cv2.erode(mask, np.ones((5, 5), np.uint8)) > 0]
    cv2.setRNGSeed(0)
    _, idx, cent = cv2.kmeans(px[::7].copy(), 6, None, (3, 20, .5), 2, cv2.KMEANS_PP_CENTERS)
    cent = cent[np.bincount(idx.ravel(), minlength=6) > .02 * len(idx)]
    top = cv2.erode(has(out_labels, "top", "dress", "scarf").astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    d = np.linalg.norm(lab(result)[:, :, None] - cent, axis=-1).min(-1)
    odd = cv2.morphologyEx(((d > 22) & top).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    return odd.sum() / max(top.sum(), 1)


def restore(person, labels, out, out_labels):
    """Fora da peça (e do corpo que ela cobria), usa os pixels da foto original."""
    region = (has(out_labels, "top", "dress", "scarf", "arms", "torso")
              | has(labels, "top", "dress", "scarf", "arms", "torso")).astype(np.uint8)
    k = max(3, out.shape[0] // 90) | 1
    a = cv2.GaussianBlur(cv2.dilate(region, np.ones((k, k), np.uint8)).astype(np.float32), (0, 0), k / 3)
    a[has(labels, "face", "hair")] *= .0
    a = cv2.GaussianBlur(a, (0, 0), 1)[..., None]
    return (out * a + person * (1 - a)).astype(np.uint8)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("person")
    ap.add_argument("garment")
    ap.add_argument("--seeds", default="1,2,3,4")
    ap.add_argument("--steps", type=int, default=12)
    a = ap.parse_args()
    from fashn_vton import TryOnPipeline

    load = lambda p: np.array(ImageOps.exif_transpose(Image.open(p)).convert("RGB"))
    person, garment = load(a.person), load(a.garment)
    pipe = TryOnPipeline(weights_dir=os.path.join(os.environ["LOCALAPPDATA"], "drapia", "fashn", "weights"))
    s = 864 / person.shape[0]
    if s > 1:
        person = cv2.resize(person, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    labels = np.asarray(pipe.hp_model.predict(person))
    mask = cut_garment(garment)
    start = paste(person, labels, garment, mask)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = f"{Path(a.person).stem}__{Path(a.garment).stem}"
    shown = [("original", person), ("colagem automatica", start)]
    for seed in map(int, a.seeds.split(",")):
        t0 = time.perf_counter()
        r = np.array(pipe(person_image=Image.fromarray(start), garment_image=Image.fromarray(garment), category="tops",
                          garment_photo_type="flat-lay", num_timesteps=a.steps, seed=seed).images[0])
        size = r.shape[1::-1]
        r_labels = np.asarray(pipe.hp_model.predict(r))
        odd = invented(r, r_labels, garment, mask)
        final = restore(cv2.resize(person, size, interpolation=cv2.INTER_AREA),
                        cv2.resize(labels.astype(np.uint8), size, interpolation=cv2.INTER_NEAREST),
                        r, r_labels)
        Image.fromarray(final).save(out / f"{name}__s{seed}.png")
        shown.append((f"semente {seed} | estranho {odd:.1%}", final))
        print(f"semente {seed}: {time.perf_counter() - t0:.0f} s, tecido estranho {odd:.1%}", flush=True)
    H, cells = 640, []
    for t, i in shown:
        c = Image.fromarray(i).resize((round(i.shape[1] * H / i.shape[0]), H))
        ImageDraw.Draw(c).text((6, 6), t, fill="red", font_size=22)
        cells.append(c)
    W = max(c.width for c in cells)
    sheet = Image.new("RGB", (W * 3, H * -(-len(cells) // 3)), "white")
    for n, c in enumerate(cells):
        sheet.paste(c, (n % 3 * W, n // 3 * H))
    sheet.save(out / f"{name}__folha.jpg", quality=92)
