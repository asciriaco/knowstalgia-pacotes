"""Testes das fotografias (sem rede)."""
import json

from fotos import DOCS, ESCOLHIDAS, LIVRES, chaves, montar


def test_sem_autor_ou_licenca_livre_nao_entra():
    wd = {"1": {"imagem": "a.jpg"}, "2": {"imagem": "b.jpg"}, "3": {"imagem": "c.jpg"}}
    cred = {"a.jpg": ("Ana", "CC BY-SA 4.0"), "b.jpg": ("", "CC BY 4.0"), "c.jpg": ("Rui", "Fair use"), "z.jpg": ("Zé", "CC0")}
    d = montar({"1", "2", "3"}, {"couve": "1", "alho": None}, wd, {"especies": {}, "culturas": {"alho": "z.jpg"}}, cred)
    assert set(d["especies"]) == {"1"}
    assert d["culturas"] == {"couve": ["a.jpg", "Ana", "CC BY-SA 4.0"], "alho": ["z.jpg", "Zé", "CC0"]}


def test_publicadas():
    ler = lambda n: json.loads((DOCS / n).read_text(encoding="utf-8"))
    d, horta, pesca = ler("fotos.json"), ler("horta.json"), ler("pesca.json")
    for f, autor, lic in [*d["especies"].values(), *d["culturas"].values()]:
        assert f and autor and LIVRES.match(lic), (f, autor, lic)
    br = {c["id"] for c in horta["culturas_br"]}
    assert set(d["culturas"]) - br == {c["id"] for c in horta["culturas"]}
    assert len(br - set(d["culturas"])) <= 3  # as do Brasil sem fotografia na Wikidata ficam com o desenho
    assert {str(e["gbif"]) for e in pesca["indice"]["especies"]} <= set(d["especies"])
    ks, _ = chaves(pesca, horta)
    assert "1" not in ks and set(d["especies"]) <= ks  # a chave 1 é o reino animal inteiro
    esc = json.loads(ESCOLHIDAS.read_text(encoding="utf-8"))
    for c, f in esc["culturas"].items():
        assert d["culturas"][c][0] == f
