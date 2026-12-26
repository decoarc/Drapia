import threading

from fastapi.testclient import TestClient
from test_server import FakeEngine, ctx, png, wait  # noqa: F401  (também ajusta o caminho de import)

from server import create_app  # noqa: E402

RED, BLUE = png(), png(color=(10, 10, 200))


def add(c, kind="garments", image=RED, **data):
    return c.post(f"/api/items/{kind}", files={"image": ("a.png", image)}, data=data)


def try_on(c, **data):
    files = {k: ("a.png", data.pop(k)) for k in ("person", "garment") if k in data}
    r = c.post("/api/jobs", data=data, files=files or None)
    assert r.status_code == 200, r.text
    j = wait(c, r.json()["id"])
    assert j["state"] == "done"
    return j["result"]


def test_guarda_edita_e_sobrevive_a_reinicio(tmp_path):
    c = TestClient(create_app(FakeEngine(), tmp_path), base_url="http://127.0.0.1:8420")
    item = add(c, name="  Camisa azul ", type="Camisa", notes="linho").json()
    assert (item["name"], item["type"], item["notes"]) == ("Camisa azul", "Camisa", "linho")
    url = f"/api/items/garments/{item['id']}"
    before = c.get(url + "/image").content
    assert c.patch(url, data={"name": "Camisa clara", "type": "Camisa", "notes": ""}).json()["notes"] == ""
    assert c.get(url + "/image").content == before  # editar os dados não troca a foto
    changed = c.patch(url, data={"name": "Camisa clara", "type": "Camisa"}, files={"image": ("b.png", BLUE)}).json()
    assert c.get(url + "/image").content != before and changed["updated"] > item["updated"]
    again = TestClient(create_app(FakeEngine(), tmp_path), base_url="http://127.0.0.1:8420")
    assert again.get("/api/items/garments").json() == [changed]
    assert again.get("/api/items/people").json() == []


def test_nome_vazio_ganha_um_padrao(ctx):
    c, *_ = ctx
    assert add(c, type="Jaqueta").json()["name"] == "Jaqueta"
    assert add(c, "people").json()["name"] == "Foto"


def test_recusa_entradas_invalidas(ctx):
    c, *_ = ctx
    assert add(c, type="Foguete").status_code == 422
    assert add(c, image=b"nada").status_code == 415
    assert add(c, name="x" * 81).status_code == 422
    assert add(c, "outros").status_code == 404
    assert c.post("/api/items/garments", data={"name": "a"}).status_code == 422
    for bad in ("0" * 32, "..", "%2e%2e"):
        assert c.get(f"/api/items/garments/{bad}/image").status_code == 404
        assert c.delete(f"/api/items/garments/{bad}").status_code in (404, 405)
    assert c.get("/api/items/garments").json() == []
    assert c.post("/api/jobs", data={"person_id": "0" * 32, "garment_id": "0" * 32}).status_code == 404


def test_prova_com_itens_salvos_sem_enviar_de_novo(ctx):
    c, e, d = ctx
    p, g = add(c, "people").json()["id"], add(c, image=BLUE).json()["id"]
    r = try_on(c, person_id=p, garment_id=g)
    assert (d / r["id"] / "garment.png").read_bytes() == c.get(f"/api/items/garments/{g}/image").content
    try_on(c, person=RED, garment_id=g)  # salvo e enviado podem se misturar


def test_uso_conta_provas_salvas_enviadas_e_repetidas(ctx):
    c, *_ = ctx
    r = try_on(c, person=RED, garment=BLUE)  # antes de guardar a foto
    p = add(c, "people").json()["id"]
    try_on(c, person_id=p, garment=BLUE)
    try_on(c, source=r["id"])  # "Outra versão"
    try_on(c, person=BLUE, garment=BLUE)  # outra pessoa
    assert c.get(f"/api/items/people/{p}/usage").json() == {"count": 3}


def test_excluir_so_o_item_ou_tambem_as_provas(ctx):
    c, _, d = ctx
    p, g = add(c, "people").json()["id"], add(c, image=BLUE).json()["id"]
    try_on(c, person_id=p, garment_id=g)
    other = try_on(c, person=BLUE, garment=RED)
    assert c.delete(f"/api/items/garments/{g}").json() == {"deleted": 0}
    assert len(c.get("/api/results").json()) == 2
    assert c.delete(f"/api/items/people/{p}?trials=true").json() == {"deleted": 1}
    assert [m["id"] for m in c.get("/api/results").json()] == [other["id"]]
    assert c.get("/api/items/people").json() == c.get("/api/items/garments").json() == []


def test_nao_apaga_provas_enquanto_uma_esta_em_andamento(ctx):
    c, e, d = ctx
    p = add(c, "people").json()["id"]
    e.block = threading.Event()
    jid = c.post("/api/jobs", data={"person_id": p}, files={"garment": ("a.png", BLUE)}).json()["id"]
    assert c.delete(f"/api/items/people/{p}?trials=true").status_code == 409
    assert len(c.get("/api/items/people").json()) == 1
    e.block.set()
    assert wait(c, jid)["state"] == "done"
    assert c.delete(f"/api/items/people/{p}?trials=true").json() == {"deleted": 1}


def test_ignora_sobra_de_gravacao_interrompida(tmp_path):
    left = tmp_path / "data" / "garments" / ("a" * 32)
    left.mkdir(parents=True)
    (left / "garment.png").write_bytes(b"x")
    c = TestClient(create_app(FakeEngine(), tmp_path), base_url="http://127.0.0.1:8420")
    assert c.get("/api/items/garments").json() == [] and not left.exists()
