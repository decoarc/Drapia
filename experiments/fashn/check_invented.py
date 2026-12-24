"""Confere o verificador `invented` contra imagens já classificadas a olho."""
from pathlib import Path

import numpy as np
from fashn_human_parser import FashnHumanParser
from guided import cut_garment, invented
from PIL import Image

load = lambda p: np.array(Image.open(p).convert("RGB"))
o = Path("experiments/fashn/outputs")
g = load("fixtures/private/garments/zara-jacket.png")
m, hp = cut_garment(g), FashnHumanParser(device="cpu")
bad = ["man-shorts__zara-jacket__s42", "man-shorts__zara-jacket__s7", "explore/com_mascara", "explore/semente_1",
       "explore/fidelidade_3.0", "explore/mascara_+_fid._3.0"]
good = ["explore/semente_2", "explore/parte_da_montagem", "explore/montagem_semente_1"]
for kind, names in (("RUIM", bad), ("BOA ", good)):
    for n in names:
        i = load(o / f"{n}.png")
        print(kind, n, f"{invented(i, np.asarray(hp.predict(i)), g, m):.1%}", flush=True)
