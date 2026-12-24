"""Protótipo: jaqueta fechada de manga longa sobre uma foto. Pontos da peça vêm de um .json ao lado da foto.

Uso: python jacket.py PESSOA PECA SAIDA [--debug]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from tryon import (BODY_SKIN, FACE, HAIR, cut_garment, detect_pose, draw_points, march, read_image, segment_person,
                   tps_warp)


def arm_targets(pose, side, sgn, body, sw, fractions, armpit, seam):
    """Bordas externa e interna da manga ao longo do braço dobrado."""
    sh, el, wr = (pose[k + side] for k in ("sh_", "el_", "wr_"))
    wr = wr + .04 * (wr - el)
    a, b = np.linalg.norm(el - sh), np.linalg.norm(wr - el)
    outer, inner = [], []
    for u in fractions:
        d = u * (a + b)
        p = sh + (el - sh) * d / a if d < a else el + (wr - el) * (d - a) / b
        # direção suavizada em torno do cotovelo, para a manga dobrar sem quina
        w = np.clip((d - .7 * a) / (.6 * a), 0, 1)
        t = (1 - w) * (el - sh) / a + w * (wr - el) / b
        t /= np.linalg.norm(t)
        n = np.array([-t[1], t[0]])
        n = n if n[0] * sgn > 0 else -n
        half = np.clip(march(body, p, n, .35 * sw), .10 * sw, .24 * sw)
        outer.append(p + n * (half + .06 * sw))
        inner.append(p - n * (.14 - .02 * u) * sw)
    outer[0], inner[0] = seam, armpit
    return outer, inner


def targets(pose, probs, g):
    body = probs[..., 0] < .5
    sl, sr = pose["sh_l"], pose["sh_r"]
    sw = np.linalg.norm(sr - sl)
    across = (sr - sl) / sw
    mid = (sl + sr) / 2
    down = np.array([-across[1], across[0]])
    kx = 1.46 * sw / np.linalg.norm(np.subtract(g["seam_r"], g["seam_l"]))
    ky = .86 * kx  # tamanho maior alarga mais do que alonga
    v = mid - down * .12 * sw
    place = lambda p: v + across * (p[0] - g["v"][0]) * kx + down * (p[1] - g["v"][1]) * ky
    t = {k: place(p) for k, p in g.items() if isinstance(p, list) and k != "opening"}
    for s, sgn in (("l", -1), ("r", 1)):
        # ombro encosta na silhueta real
        base = t["shoulder_" + s] + down * .25 * sw
        up = np.clip(march(body, base, -down, .5 * sw), .15 * sw, .40 * sw)
        t["shoulder_" + s] = base - down * (up + .035 * sw)
        base = pose["sh_" + s] + down * .03 * sw
        out = np.clip(march(body, base, across * sgn, .45 * sw), .12 * sw, .32 * sw)
        t["seam_" + s] = base + across * sgn * (out + .04 * sw)
    return t, sw, body


def dress(person_path, garment_path, debug=None):
    person = read_image(person_path)
    s = 1200 / max(person.shape[:2])
    if s > 1:
        person = cv2.resize(person, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    garment = read_image(garment_path)
    g = json.loads(Path(garment_path).with_suffix(".json").read_text("utf8"))
    pose, probs = detect_pose(person), segment_person(person)
    mask = cut_garment(garment)
    t, sw, body = targets(pose, probs, g)
    size = person.shape[1::-1]
    kern = np.ones((3, 3), np.uint8)
    core = cv2.erode(mask, kern)
    filled = cv2.inpaint(garment, cv2.dilate(mask, kern, iterations=6) - cv2.erode(core, kern), 3, cv2.INPAINT_TELEA)
    blur = lambda a, r: cv2.GaussianBlur(a.astype(np.float32), (0, 0), max(r, .3))
    poly = lambda pts: cv2.fillPoly(np.zeros(mask.shape, np.uint8), [np.array(pts, np.int32)], 1)

    layers, dbg = [], dict(t)
    keys = [k for k, p in g.items() if k in t]
    src, dst = np.array([g[k] for k in keys], float), np.array([t[k] for k in keys])
    sleeves = {}
    torso = core.copy()
    for side in "lr":
        q = g["sleeve_" + side]
        far = -30 if side == "l" else 30  # folga para fora: a silhueta recortada define a borda real
        ring = [[x + far, y] for x, y in q["outer"]]
        ring[0] = q["outer"][0]
        ring[-1][1] += 20
        sleeves[side] = poly(ring + [[q["inner"][-1][0], q["inner"][-1][1] + 20]] + q["inner"][::-1]) & core
        torso &= 1 - sleeves[side]
    # abaixo da barra só pode sobrar o puxador do zíper, no centro
    yy, xx = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
    (x0, h0), (x1, h1) = g["hem_l"], g["hem_r"]
    below = yy > h0 + (xx - x0) * (h1 - h0) / (x1 - x0) + 2
    torso[below & (np.abs(xx - g["v"][0]) > .08 * (x1 - x0))] = 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(torso)
    torso = (lab == 1 + stats[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)
    # o tronco continua um pouco por baixo da manga, para não abrir fresta na costura
    grown = cv2.dilate(torso, np.ones((1, 17), np.uint8)) & core
    y0, y1 = int(g["armpit_l"][1]) - 40, int(min(g["hem_l"][1], g["hem_r"][1])) - 4
    torso[y0:y1] = grown[y0:y1]
    opening = poly(g["opening"]) & torso
    color = tps_warp(filled, src, dst, size)
    layers.append(("forro", color * .62, tps_warp(opening.astype(np.float32), src, dst, size)))
    layers.append(("tronco", color, tps_warp((torso & (1 - opening)).astype(np.float32), src, dst, size)))
    for side, sgn in (("l", -1), ("r", 1)):
        q = {k: np.array(p, float) for k, p in g["sleeve_" + side].items()}
        c = (q["outer"] + q["inner"]) / 2
        f = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        o, i = arm_targets(pose, side, sgn, body, sw, f / f[-1], t["armpit_" + side], t["seam_" + side])
        # logo abaixo da axila a manga segue livre; fixar esse ponto a empurraria sobre o peito
        a, b = np.r_[q["outer"], np.delete(q["inner"], 1, 0)], np.array(o + i[:1] + i[2:])
        dbg.update({f"o{side}{n}": p for n, p in enumerate(o)} | {f"i{side}{n}": p for n, p in enumerate(i)})
        layers.append(("manga", tps_warp(filled, a, b, size), tps_warp(sleeves[side].astype(np.float32), a, b, size)))

    head = probs[..., HAIR] + probs[..., FACE]
    neck = np.zeros(person.shape[:2], np.uint8)
    c = (pose["sh_l"] + pose["sh_r"]) / 2
    cv2.ellipse(neck, tuple(int(x) for x in c), (int(.32 * sw), int(.6 * sw)), 0, 0, 360, 1, -1)
    sharp = lambda p: np.clip((p - .35) / .3, 0, 1)
    fronts = {"forro": sharp(head + probs[..., BODY_SKIN] * neck)}
    not_bg = 1 - probs[..., 0]
    out = person.astype(np.float32)
    for name, col, alpha in layers:
        front = fronts.get(name, sharp(head))
        a = blur(alpha, .8) * (1 - front)
        dist = cv2.distanceTransform((alpha > .5).astype(np.uint8), cv2.DIST_L2, 5)
        volume = 1.0 if name == "forro" else .72 + .28 * np.clip(dist / (.13 * sw), 0, 1) ** .6
        shadow = blur(a, .045 * sw) * .5 * (1 - a) * (1 - front) * not_bg
        out *= (1 - shadow)[..., None]
        out = out * (1 - a)[..., None] + col.astype(np.float32) * (volume * a)[..., None]
    out = np.clip(out, 0, 255).astype(np.uint8)
    if debug:
        cut = garment.copy()
        cut[mask == 0] = (200, 0, 200)
        cut = cv2.resize(cut, None, fx=size[1] / cut.shape[0], fy=size[1] / cut.shape[0])
        cv2.imwrite(debug, np.hstack([cut, draw_points(draw_points(person, dbg), pose, (0, 255, 0)), out]))
    return person, garment, out


if __name__ == "__main__":
    p, g, o = sys.argv[1:4]
    Path(o).parent.mkdir(parents=True, exist_ok=True)
    person, garment, out = dress(p, g, o.rsplit(".", 1)[0] + "-debug.jpg" if "--debug" in sys.argv else None)
    cv2.imwrite(o, out)
    h = out.shape[0]
    pad = np.full((h, int(garment.shape[1] * h * .6 / garment.shape[0]), 3), 240, np.uint8)
    gi = cv2.resize(garment, (pad.shape[1], int(h * .6)))
    y = (h - gi.shape[0]) // 2
    pad[y:y + gi.shape[0]] = gi
    cv2.imwrite(o.rsplit(".", 1)[0] + "-comparativo.jpg", np.hstack([person, pad, out]))
