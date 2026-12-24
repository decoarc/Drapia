"""Protótipo do provador geométrico: foto da pessoa + foto da camiseta -> foto composta.

Só usa modelos pequenos (pose, segmentação da pessoa, recorte da peça), sem IA generativa.
Limite conhecido: camisetas de manga curta, vistas de frente e abertas.

Uso: python tryon.py PESSOA PECA SAIDA [--debug]
"""
import argparse
import time
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import onnxruntime as ort
from mediapipe.tasks.python import BaseOptions, vision

WEIGHTS = Path(__file__).parent / "weights"
MAX_SIDE = 1024
# Classes do selfie_multiclass_256x256
HAIR, BODY_SKIN, FACE, CLOTHES = 1, 2, 3, 4


def read_image(path, max_side=MAX_SIDE):
    img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)
    if img is None:
        raise SystemExit(f"Imagem inválida: {path}")
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if img.shape[2] == 4:  # transparência vira fundo branco
        a = img[..., 3:] / 255.0
        img = (img[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
    s = max_side / max(img.shape[:2])
    if s < 1:
        img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    return img


# ---------- pessoa ----------

def detect_pose(img):
    opts = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=(WEIGHTS / "pose_landmarker_full.task").read_bytes()))
    with vision.PoseLandmarker.create_from_options(opts) as lm:
        res = lm.detect(mp.Image(mp.ImageFormat.SRGB, cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
    if not res.pose_landmarks:
        raise SystemExit("Nenhuma pessoa encontrada na foto.")
    h, w = img.shape[:2]
    p = np.array([[l.x * w, l.y * h] for l in res.pose_landmarks[0]])
    # "l"/"r" = esquerda/direita da IMAGEM, não da pessoa
    ids = dict(sh=(12, 11), el=(14, 13), wr=(16, 15), hip=(24, 23))
    pose = {}
    for name, pair in ids.items():
        pose[name + "_l"], pose[name + "_r"] = p[pair[0]], p[pair[1]]
    if pose["sh_l"][0] > pose["sh_r"][0]:
        raise SystemExit("A pessoa parece estar de costas; o protótipo só aceita vista de frente.")
    return pose


def segment_person(img):
    """Probabilidade por classe, no tamanho da imagem. Recorta a pessoa antes, pois o modelo vê só 256x256."""
    opts = vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_buffer=(WEIGHTS / "selfie_multiclass_256x256.tflite").read_bytes()),
        output_confidence_masks=True)
    with vision.ImageSegmenter.create_from_options(opts) as seg:
        res = seg.segment(mp.Image(mp.ImageFormat.SRGB, cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
    h, w = img.shape[:2]
    probs = np.stack([np.squeeze(m.numpy_view()).copy() for m in res.confidence_masks], -1)
    return cv2.resize(probs, (w, h), interpolation=cv2.INTER_LINEAR)


# ---------- peça ----------

def cut_garment(img):
    """Máscara 0..1 da peça com u2netp, refinada por GrabCut."""
    sess = ort.InferenceSession(str(WEIGHTS / "u2netp.onnx"), providers=["CPUExecutionProvider"])
    x = cv2.cvtColor(cv2.resize(img, (320, 320)), cv2.COLOR_BGR2RGB).astype(np.float32)
    x = (x / max(x.max(), 1) - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    y = sess.run(None, {sess.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    y = (y - y.min()) / (np.ptp(y) + 1e-6)
    prob = cv2.resize(y, img.shape[1::-1])
    gc = np.full(prob.shape, cv2.GC_PR_BGD, np.uint8)
    gc[prob > 0.5] = cv2.GC_PR_FGD
    gc[prob > 0.95] = cv2.GC_FGD
    gc[prob < 0.03] = cv2.GC_BGD
    cv2.grabCut(img, gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    mask = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n < 2:
        raise SystemExit("Não consegui recortar a peça.")
    mask = (lab == 1 + stats[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(mask, cnts, -1, 1, -1)  # tapa buracos (estampas claras)
    return mask


def farthest(pts, a, b, inward):
    """Ponto do contorno mais distante da reta a-b, do lado de `inward`."""
    d = (b - a) / (np.linalg.norm(b - a) + 1e-6)
    n = np.array([-d[1], d[0]])
    if n @ (inward - a) < 0:
        n = -n
    return pts[((pts - a) @ n).argmax()]


def contour_path(c, a, b):
    """Trecho mais curto do contorno entre os pontos a e b, em ordem."""
    i = np.abs(c - a).sum(1).argmin()
    j = np.abs(c - b).sum(1).argmin()
    fwd = np.roll(c, -i, 0)[:(j - i) % len(c) + 1]
    bwd = np.roll(c[::-1], i + 1, 0)[:(i - j) % len(c) + 1]
    return fwd if len(fwd) < len(bwd) else bwd


def garment_landmarks(mask):
    """Pontos da camiseta pela silhueta: gola, ombros, punhos, axilas, cintura e barra."""
    ys, xs = np.nonzero(mask)
    y0, H = ys.min(), np.ptp(ys)
    cx = np.median(xs[ys > y0 + .6 * H])
    cnt = max(cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
    c = cnt[:, 0].astype(float)
    g = {}
    for side, sgn in (("l", -1), ("r", 1)):
        half = c[(c[:, 0] - cx) * sgn > 0]
        low = half[half[:, 1] > y0 + .75 * H]
        hem = low[(low[:, 0] * sgn + 1.5 * low[:, 1]).argmax()]
        up = half[half[:, 1] < y0 + .6 * H]
        tip = up[(up[:, 0] * sgn).argmax()]
        inside = np.array([cx, y0 + .4 * H])
        # axila: ponto mais reentrante do contorno entre a ponta da manga e a barra
        arm = farthest(contour_path(c, tip, hem), tip, hem, inside)
        # canto interno do punho: ponto mais saliente entre a ponta da manga e a axila
        cuff_in = farthest(contour_path(c, tip, arm), tip, arm, tip + [0, H])
        width = abs(arm[0] - cx)
        top = lambda x: np.array([x, mask[:, int(x)].argmax()], float)
        near = up[np.abs(up[:, 0] - cx) < .75 * width]
        g["neck_" + side] = near[near[:, 1].argmin()]
        g["sh_" + side] = top(arm[0] + sgn * .06 * width)
        g["cuff_out_" + side], g["cuff_in_" + side] = tip, cuff_in
        g["arm_" + side], g["hem_" + side] = arm, hem
        flank = half[half[:, 1] > arm[1]]
        g["waist_" + side] = flank[np.abs(flank[:, 1] - (arm[1] + hem[1]) / 2).argmin()]
    return g


# ---------- ajuste ----------

def march(mask, start, direction, limit):
    """Distância de `start` até sair da máscara, andando em `direction`."""
    h, w = mask.shape
    for d in range(int(limit)):
        x, y = (start + direction * d).astype(int)
        if not (0 <= x < w and 0 <= y < h) or not mask[y, x]:
            return d
    return limit


def find_old_hem(person, clothes, mid, down, torso, sw):
    """Barra da roupa atual: maior mudança de cor entre a roupa de cima e a de baixo."""
    lab = cv2.cvtColor(person, cv2.COLOR_BGR2LAB).astype(float)
    ds = np.arange(int(.7 * torso), int(1.5 * torso))
    rows = []
    for d in ds:
        x, y = mid + down * d
        x0, x1 = int(max(0, x - .25 * sw)), int(x + .25 * sw)
        if y >= person.shape[0] or clothes[int(y), x0:x1].mean() < .5:
            break
        rows.append(np.median(lab[int(y), x0:x1], 0))
    win = max(4, int(.05 * sw))
    if len(rows) < 3 * win:
        return None
    rows = np.array(rows)
    diff = [np.linalg.norm(rows[i - win:i].mean(0) - rows[i:i + win].mean(0)) for i in range(win, len(rows) - win)]
    return ds[win + int(np.argmax(diff))] if max(diff) > 18 else None


def target_landmarks(person, pose, probs, g):
    """Onde cada ponto da peça deve cair no corpo. Devolve também a barra da roupa antiga."""
    clothes, body = probs[..., CLOTHES] > .5, probs[..., 0] < .5
    sl, sr = pose["sh_l"], pose["sh_r"]
    sw = np.linalg.norm(sr - sl)
    across = (sr - sl) / sw
    mid = (sl + sr) / 2
    down = (pose["hip_l"] + pose["hip_r"]) / 2 - mid
    torso = np.linalg.norm(down)
    down = down / torso
    k = 1.25 * sw / np.linalg.norm(g["sh_r"] - g["sh_l"])  # escala peça -> corpo
    t = {}
    for side, sgn in (("l", -1), ("r", 1)):
        sh, el = pose["sh_" + side], pose["el_" + side]
        arm_len = np.linalg.norm(el - sh)
        arm = (el - sh) / arm_len
        out = np.array([-arm[1], arm[0]])
        ref = across * sgn if arm @ down > 0 else -down  # braço levantado: "fora" é para cima
        out = out if out @ ref > 0 else -out
        neck_w = np.clip(abs(g["neck_r"] - g["neck_l"])[0] * k / 2, .26 * sw, .36 * sw)
        neck = mid + across * sgn * neck_w
        t["neck_" + side] = neck - down * np.clip(march(clothes, neck, -down, .4 * sw), .12 * sw, .30 * sw)
        s = sh + across * sgn * .10 * sw
        t["sh_" + side] = s - down * (np.clip(march(body, s, -down, .3 * sw), .06 * sw, .22 * sw) + .02 * sw)
        t["arm_" + side] = sh + across * sgn * .09 * sw + down * .42 * sw
        # manga: comprimento da peça, mas nunca menor que a manga que a pessoa já veste
        old = march(clothes, sh, arm, 1.1 * arm_len)
        sleeve = np.linalg.norm((g["cuff_out_" + side] + g["cuff_in_" + side]) / 2
                                - (g["sh_" + side] + g["arm_" + side]) / 2) * k + .12 * sw
        sleeve = np.clip(max(min(sleeve, .72 * arm_len), old + .05 * sw), .35 * arm_len, .95 * arm_len)
        c = sh + arm * sleeve
        half = np.clip(march(body, c, out, .35 * sw), .12 * sw, .24 * sw) + .04 * sw
        t["cuff_out_" + side] = c + out * half
        # lado interno: mede a pele do braço logo abaixo da manga atual, para não invadir o tronco
        skin = probs[..., BODY_SKIN] > .5
        inner = [march(skin, sh + arm * d, -out, .3 * sw) for d in np.linspace(old + .06 * sw, 1.1 * arm_len, 6)]
        inner = [d for d in inner if d > 2]
        half_in = np.clip(np.median(inner) if inner else .8 * half, .08 * sw, .22 * sw) + .03 * sw
        t["cuff_in_" + side] = c - out * half_in
        # base interna da manga: acompanha o braço e passa por cima do tronco
        if arm @ down > .6:
            t["under_" + side] = sh + arm * min(.40 * sw, .7 * sleeve) - out * (half_in + .02 * sw)
        else:  # braço levantado: a base da manga encontra a axila do tronco
            t["under_" + side] = t["arm_" + side] - across * sgn * .06 * sw
            t["sh_" + side] = t["sh_" + side] - across * sgn * .04 * sw
    length = (g["hem_l"][1] + g["hem_r"][1] - g["neck_l"][1] - g["neck_r"][1]) / 2 * k - .2 * sw
    length = np.clip(length, 1.0 * torso, 1.25 * torso)
    old_hem = find_old_hem(person, probs[..., CLOTHES], mid, down, torso, sw)
    if old_hem:
        length = max(length, old_hem + .08 * sw)
    for name, d in (("waist", (.42 * sw + length) / 2), ("hem", length)):
        c = mid + down * d
        for side, sgn in (("l", -1), ("r", 1)):
            e = np.clip(march(clothes, c, across * sgn, .8 * sw), .40 * sw, .66 * sw) + .04 * sw
            t[name + "_" + side] = c + across * sgn * e
    return t, old_hem


def tps_warp(img, src, dst, size, interp=cv2.INTER_LINEAR, border=0):
    """Thin-plate spline: para cada pixel do destino, calcula de onde ele vem na peça."""
    w, h = size
    n = len(src)

    def U(d2):
        return d2 * np.log(d2 + 1e-9)

    s = max(size)
    d = dst / s
    K = U(((d[:, None] - d[None]) ** 2).sum(-1)) + 1e-4 * np.eye(n)
    P = np.c_[np.ones(n), d]
    A = np.block([[K, P], [P.T, np.zeros((3, 3))]])
    coef = np.linalg.solve(A, np.r_[src, np.zeros((3, 2))])
    step = 4  # campo suave: calcula em grade reduzida e interpola
    gx, gy = np.meshgrid(np.arange(0, w + step, step), np.arange(0, h + step, step))
    q = np.c_[gx.ravel(), gy.ravel()] / s
    f = U(((q[:, None] - d[None]) ** 2).sum(-1)) @ coef[:n] + np.c_[np.ones(len(q)), q] @ coef[n:]
    f = f.reshape(*gx.shape, 2).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / step
    m = cv2.remap(f, xx, yy, cv2.INTER_LINEAR)
    return cv2.remap(img, m[..., 0], m[..., 1], interp, borderMode=cv2.BORDER_CONSTANT, borderValue=border)


# ---------- composição ----------

def split_garment(mask, g):
    """Separa tronco e mangas pela costura ombro-axila. O tronco avança um pouco por baixo da manga."""
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w]
    width = np.linalg.norm(g["arm_r"] - g["arm_l"])
    torso, parts = mask.astype(bool), {}
    for side, sgn in (("l", -1), ("r", 1)):
        a, b = g["sh_" + side], g["arm_" + side]
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        n = n if n[0] * sgn > 0 else -n
        dist = (xx - a[0]) * n[0] + (yy - a[1]) * n[1]
        # abaixo da axila tudo é tronco, exceto a manga pendurada ao lado
        lab = cv2.connectedComponents(((mask > 0) & (dist > 0)).astype(np.uint8))[1]
        tip = g["cuff_out_" + side] + (g["arm_" + side] + g["sh_" + side]) / 2
        cy, cx = int(tip[1] / 2), int(tip[0] / 2)
        sleeve = (lab == lab[cy, cx]) & (lab > 0)
        c = g["cuff_in_" + side]
        flank = (yy > b[1]) & ((xx - b[0]) * sgn < (yy - b[1]) * max(0, (c[0] - b[0]) * sgn / max(1, c[1] - b[1])) * .5)
        sleeve &= ~flank & (yy < max(c[1], g["cuff_out_" + side][1]) + .04 * width)
        parts[side] = sleeve
        along = ((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / np.linalg.norm(b - a)
        torso &= ~(sleeve & (dist > .06 * width * np.clip((along - .15) / .3, 0, 1)))
    return torso.astype(np.uint8), {k: v.astype(np.uint8) for k, v in parts.items()}


def warp_layers(garment, mask, g, t, size):
    """Lista [(nome, cor, alfa)] do fundo para a frente."""
    torso, sleeves = split_garment(mask, g)
    layers = []
    names = [n + s for s in "lr" for n in ("neck_", "sh_", "arm_", "waist_", "hem_")]
    jobs = [("torso", torso, [(g[n], t[n]) for n in names])]
    for s in "lr":  # manga: quadrilátero ombro-punho-axila, em perspectiva (não dobra)
        jobs.append((s, sleeves[s], [(g[a + s], t[b + s]) for a, b in (
            ("sh_", "sh_"), ("cuff_out_", "cuff_out_"), ("cuff_in_", "cuff_in_"), ("arm_", "under_"))]))
    kern = np.ones((3, 3), np.uint8)
    inner_all = cv2.erode(mask, kern, iterations=2)
    # cor estendida para fora da peça, para o fundo da foto original não vazar na borda
    ring = cv2.dilate(mask, kern, iterations=6) - inner_all
    filled = cv2.inpaint(garment, ring, 3, cv2.INPAINT_TELEA)
    for name, m, pairs in jobs:
        src, dst = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
        part = (m & inner_all).astype(np.float32)
        if name == "torso":
            layers.append((name, tps_warp(filled, src, dst, size), tps_warp(part, src, dst, size)))
        else:
            src, dst = src.astype(np.float32), dst.astype(np.float32)
            if cv2.isContourConvex(src.reshape(-1, 1, 2)) and cv2.isContourConvex(dst.reshape(-1, 1, 2)):
                M = cv2.getPerspectiveTransform(src, dst)
            else:  # quadrilátero côncavo não tem perspectiva válida: usa a melhor transformação afim
                A = np.linalg.lstsq(np.c_[src, np.ones(4)], dst, rcond=None)[0].T
                M = np.r_[A, [[0, 0, 1]]]
                print(f"aviso: manga {name} côncava, usando afim")
            layers.append((name, cv2.warpPerspective(filled, M, size), cv2.warpPerspective(part, M, size)))
    return layers


def compose(person, probs, pose, layers, old_hem):
    sw = np.linalg.norm(pose["sh_r"] - pose["sh_l"])
    blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
    k = max(3, int(.03 * sw)) | 1
    clothes = probs[..., CLOTHES]
    h, w = clothes.shape
    union = np.max([a for *_, a in layers], 0)

    # 1. apaga a roupa antiga da parte de cima; só aparece o que a peça nova não cobre
    limit = np.nonzero(union.max(1) > .5)[0].max()
    if old_hem:
        limit = min(limit, int((pose["sh_l"][1] + pose["sh_r"][1]) / 2 + old_hem))
    old = (clothes > .35).astype(np.uint8)
    old[int(limit):] = 0
    old = cv2.dilate(old, np.ones((2 * k + 1, 2 * k + 1), np.uint8))
    half = lambda i, m: cv2.resize(i, (w // 2, h // 2), interpolation=m)
    fill = cv2.inpaint(half(person, cv2.INTER_AREA), half(old, cv2.INTER_NEAREST), 4, cv2.INPAINT_TELEA)
    fill = cv2.resize(fill, (w, h)).astype(np.float32)
    leftover = blur((old * (union < .98)).astype(np.float32), 1.0)[..., None]
    out = person * (1 - leftover) + fill * leftover

    # 2. luz: dobras da roupa antiga, ignorando a estampa dela (cor diferente da dominante)
    lab = cv2.cvtColor(person, cv2.COLOR_BGR2LAB).astype(np.float32)
    upper = (clothes > .6) & (old > 0)
    ref = np.median(lab[upper], 0) if upper.any() else np.zeros(3)
    plain = upper & (np.abs(lab[..., 0] - ref[0]) < 40) & (np.linalg.norm(lab[..., 1:] - ref[1:], axis=2) < 28)
    m = cv2.erode(plain.astype(np.uint8), np.ones((k, k), np.uint8)).astype(np.float32)
    L = lab[..., 0]
    fine = blur(L * m, .03 * sw) / (blur(m, .03 * sw) + 1e-3)
    wide = blur(L * m, .30 * sw) / (blur(m, .30 * sw) + 1e-3)
    shade = np.where(blur(m, .03 * sw) > .3, np.clip(fine / (wide + 1e-3), .75, 1.12), 1).astype(np.float32)
    shade = 1 + .6 * (blur(shade, .02 * sw) - 1)

    # 3. o que fica na frente: cabelo, rosto e pescoço em tudo; braços só sobre o tronco
    head = np.clip(probs[..., HAIR] + probs[..., FACE], 0, 1)
    neck = np.zeros((h, w), np.uint8)
    arms = neck.copy()
    c = (pose["sh_l"] + pose["sh_r"]) / 2
    cv2.ellipse(neck, tuple(int(v) for v in c), (int(.30 * sw), int(.6 * sw)), 0, 0, 360, 1, -1)
    for s in "lr":
        a, e, b = (tuple(int(v) for v in p) for p in (
            pose["sh_" + s], pose["el_" + s], pose["wr_" + s] + .35 * (pose["wr_" + s] - pose["el_" + s])))
        cv2.line(arms, a, e, 1, int(.42 * sw))
        cv2.line(arms, e, b, 1, int(.42 * sw))
    skin = probs[..., BODY_SKIN]
    sharp = lambda p: np.clip((p - .35) / .3, 0, 1)
    front_all = sharp(head + skin * neck)
    front_torso = np.maximum(front_all, sharp(skin * arms))
    not_bg = 1 - np.clip(probs[..., 0], 0, 1)

    for name, color, alpha in layers:
        a = blur(alpha, .9) * (1 - (front_torso if name == "torso" else front_all))
        dist = cv2.distanceTransform((alpha > .5).astype(np.uint8), cv2.DIST_L2, 5)
        volume = .80 + .17 * np.clip(dist / (.14 * sw), 0, 1) ** .6
        shadow = blur(a, .03 * sw) * .30 * (1 - a) * not_bg * (1 - front_all)
        out = out * (1 - shadow)[..., None]
        out = out * (1 - a)[..., None] + color * (shade * volume * a)[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def draw_points(img, pts, color=(0, 0, 255)):
    img = img.copy()
    for k, p in pts.items():
        q = tuple(int(v) for v in p)
        cv2.circle(img, q, 5, color, -1)
        cv2.putText(img, k, (q[0] + 5, q[1]), cv2.FONT_HERSHEY_SIMPLEX, .45, color, 1)
    return img


def try_on(person_path, garment_path, debug=None):
    person, garment = read_image(person_path), read_image(garment_path)
    times = {}

    def timed(name, fn, *a):
        t0 = time.perf_counter()
        r = fn(*a)
        times[name] = round((time.perf_counter() - t0) * 1000)
        return r

    pose = timed("pose", detect_pose, person)
    probs = timed("segmentação", segment_person, person)
    mask = timed("recorte", cut_garment, garment)
    g = garment_landmarks(mask)
    t, old_hem = target_landmarks(person, pose, probs, g)
    layers = timed("deformação", warp_layers, garment, mask, g, t, person.shape[1::-1])
    out = timed("composição", compose, person, probs, pose, layers, old_hem)
    if debug:
        h = person.shape[0]
        fit = lambda i: cv2.resize(i, (int(i.shape[1] * h / i.shape[0]), h))
        cut = garment.copy()
        cut[mask == 0] = (200, 0, 200)
        cls = (probs.argmax(-1) * 45).astype(np.uint8)
        cv2.imencode(".jpg", np.hstack([
            fit(draw_points(cut, g)), draw_points(draw_points(person, t), pose, (0, 200, 0)),
            cv2.applyColorMap(cls, cv2.COLORMAP_JET)]))[1].tofile(debug)
    return person, garment, out, times


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("person")
    ap.add_argument("garment")
    ap.add_argument("out")
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    dbg = str(Path(a.out).with_suffix("")) + "-debug.jpg" if a.debug else None
    *_, out, times = try_on(a.person, a.garment, dbg)
    cv2.imencode(Path(a.out).suffix, out)[1].tofile(a.out)
    print(a.out, times)
