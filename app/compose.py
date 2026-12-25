"""Composição em volta do modelo: recorta a peça, cola sobre a pessoa, devolve os pixels originais e confere o resultado.

Origem e medições: experiments/fashn/README.md. Imagens são arrays RGB uint8.
"""
import cv2
import numpy as np
from fashn_human_parser import LABELS_TO_IDS as L


class UserError(Exception):
    """Problema que a pessoa pode resolver; a mensagem vai para a tela."""


def cut_garment(img, s):
    """Máscara da peça: u2netp (sessão `s`) refinado por GrabCut."""
    x = cv2.resize(img, (320, 320)).astype(np.float32)
    x = (x / max(x.max(), 1) - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    p = cv2.resize((y - y.min()) / (np.ptp(y) + 1e-6), img.shape[1::-1])
    gc = np.select([p > .95, p > .5, p < .03], [cv2.GC_FGD, cv2.GC_PR_FGD, cv2.GC_BGD], cv2.GC_PR_BGD).astype(np.uint8)
    cv2.grabCut(img[..., ::-1].copy(), gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    m = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2:
        raise UserError("Não consegui recortar a peça. Use uma foto dela sozinha, em fundo liso.")
    return (lab == 1 + st[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)


def has(labels, *names):
    return np.isin(labels, [L[n] for n in names])


def is_worn(labels):
    """A foto da peça mostra alguém, mesmo com a cabeça cortada."""
    return has(labels, "face", "arms", "hands").mean() > .002


def worn_mask(labels):
    """Máscara da peça de cima vestida em alguém. Jaqueta aberta inclui a roupa de baixo: o analisador não as separa."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(has(labels, "top", "dress", "scarf").astype(np.uint8))
    if n < 2 or st[1:, cv2.CC_STAT_AREA].max() < .01 * labels.size:
        raise UserError("Não encontrei a peça de cima na foto. Use uma foto em que ela apareça inteira.")
    return (lab == 1 + st[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)


def paste(person, labels, garment, mask):
    """Cola a peça inteira: largura pelos braços e tronco, topo no queixo, rosto e cabelo na frente."""
    ys, xs = np.nonzero(mask)
    g = garment[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m = cv2.erode(np.pad(m, 1), np.ones((3, 3), np.uint8))[1:-1, 1:-1]
    upper = has(labels, "torso", "arms", "top", "dress", "scarf")
    if upper.mean() < .01 or not has(labels, "face").any():
        raise UserError("Não encontrei rosto e tronco na foto da pessoa. Use uma foto de frente, da cintura para cima ou de corpo inteiro.")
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
    return np.clip(out, 0, 255).astype(np.uint8)


def hem_ratio(m):
    """Altura da barra no centro da peça (mangas penduradas podem descer mais que ela)."""
    c = m[:, int(m.shape[1] * .42):int(m.shape[1] * .58)]
    rows = np.nonzero(c.mean(1) > .5)[0]
    return rows.max() / m.shape[0] if len(rows) else 1.0


def long_sleeve(m):
    """Manga longa: a peça ainda é larga (mangas) perto da altura da barra."""
    y = min(int(m.shape[0] * hem_ratio(m) * .85), m.shape[0] - 1)
    return m[y].mean() > .8


def invented(result, out_labels, garment, mask):
    """Fração da roupa gerada cuja cor não existe na peça enviada."""
    lab = lambda i: cv2.cvtColor(i, cv2.COLOR_RGB2LAB).astype(np.float32)[..., 1:]
    px = lab(garment)[cv2.erode(mask, np.ones((5, 5), np.uint8)) > 0]
    if len(px) < 7 * 50:
        return 0.0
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
    # rosto e cabelo são os originais, menos o cabelo que encosta na roupa: ele traz restos da cor antiga
    touching = cv2.dilate(region, np.ones((4 * k + 1, 4 * k + 1), np.uint8)) > 0
    a[has(labels, "face") | (has(labels, "hair") & ~touching)] = 0
    a[has(labels, "hair") & touching] = 1
    a = cv2.GaussianBlur(a, (0, 0), 1)[..., None]
    return (out * a + person * (1 - a)).astype(np.uint8)


def on_white(garment, mask):
    """Peça em fundo branco. Sem isto o modelo lê um fundo colorido como parte da roupa."""
    a = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), .8)[..., None]
    return (garment * a + 255 * (1 - a)).astype(np.uint8)


def covered_arms(labels, out_labels, mask):
    """Peça de manga curta: fração do antebraço que estava à mostra e apareceu coberta (0 se for manga longa)."""
    ys, xs = np.nonzero(mask)
    arms, hands = has(labels, "arms"), has(labels, "hands")
    if long_sleeve(mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]) or not hands.any() or arms.mean() < .002:
        return 0.0
    d = cv2.distanceTransform((~hands).astype(np.uint8), cv2.DIST_L2, 5)
    fore = arms & (d <= np.quantile(d[arms], .4))
    return float(has(out_labels, "top", "dress", "scarf")[fore].mean())
