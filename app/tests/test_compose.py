import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1]))
from compose import L, covered_arms, invented, long_sleeve, on_white  # noqa: E402


def tee():
    m = np.zeros((200, 200), np.uint8)
    m[10:190, 60:140] = 1
    m[10:70, 10:190] = 1
    return m


def test_manga():
    m = tee()
    assert not long_sleeve(m[10:190, 10:190])
    m[10:190, 10:190] = 1
    assert long_sleeve(m[10:190, 10:190])


def test_fundo_da_peca_vira_branco():
    out = on_white(np.full((200, 200, 3), 60, np.uint8), tee())
    assert (out[195, 5] == 255).all() and (out[100, 100] == 60).all()


def test_acusa_manga_inventada():
    before = np.zeros((200, 200), np.uint8)
    before[20:160, 20:40], before[160:180, 20:40] = L["arms"], L["hands"]
    after = before.copy()
    assert covered_arms(before, after, tee()) == 0
    after[20:160, 20:40] = L["top"]
    assert covered_arms(before, after, tee()) == 1


def test_acusa_cor_que_nao_e_da_peca():
    garment = np.full((200, 200, 3), (180, 80, 20), np.uint8)
    img, lab = garment.copy(), np.full((200, 200), L["top"], np.uint8)
    assert invented(img, lab, garment, tee()) == 0
    img[:, 80:120] = 245
    assert invented(img, lab, garment, tee()) > .15
