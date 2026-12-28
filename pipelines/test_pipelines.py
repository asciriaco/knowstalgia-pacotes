"""Testes dos pipelines (sem rede). Correr: python -m pytest -q (na pasta pipelines)."""
import pytest

import gbif
from montar import pacote_regiao
from regioes import REGIOES, TODAS


def feno_sintetico():
    meses = {str(m): {"total": 1000 * m, "especies": {}} for m in range(1, 13)}
    for m in (4, 5, 6):
        meses[str(m)]["especies"]["111"] = 50  # «andorinha»: só na Primavera
    meses["1"]["especies"]["222"] = 2  # rara: abaixo do limiar
    return {"regiao": "teste", "nome": "Teste", "meses": meses}


def test_pacote_regiao_filtra_e_ordena():
    esp = {"111": {"nome": "Andorinha", "cientifico": "Hirundo rustica", "grupo": "aves",
                   "imagem": "Hirundo%20rustica%2C%20Portugal.jpg"},
           "222": {"nome": None, "cientifico": "Rara rara", "grupo": "plantas"}}
    p = pacote_regiao(feno_sintetico(), esp)
    assert p["totais"] == [1000 * m for m in range(1, 13)]
    assert [l[0] for l in p["especies"]] == [111]  # a rara (2 observações) fica de fora
    assert p["especies"][0][1] == "andorinha"  # minúscula inicial, como nos guias de campo
    assert p["especies"][0][5] == "Hirundo rustica, Portugal.jpg"  # nome verdadeiro: a app codifica uma vez
    assert p["especies"][0][6] ==[0, 0, 0, 50, 50, 50, 0, 0, 0, 0, 0, 0]


def test_rotulo_que_e_o_cientifico_ou_o_genero_nao_e_nome():
    from montar import nome_portugues
    assert nome_portugues("datura stramonium", "Datura stramonium") is None
    assert nome_portugues("Smyrnium", "Smyrnium olusatrum") is None
    assert nome_portugues("Salsa", "Petroselinum crispum") == "Salsa"
    assert nome_portugues("malva", "Malva sylvestris") == "malva"  # o género em português, esse sim, é nome
    assert nome_portugues(None, "X y") is None


def test_maiusculas_trocadas_e_nomes_corrigidos_com_fonte():
    import json
    from pathlib import Path

    from montar import carregar_corrigidos, minuscula
    assert minuscula("fAVA-DE-ÁGUA") == "fava-de-água"
    assert minuscula("Felosa-comum") == "felosa-comum"
    assert minuscula("erva-de-São-João") == "erva-de-São-João"  # maiúsculas a abrir palavra: nomes próprios
    corr = carregar_corrigidos(Path(__file__).resolve().parents[1] / "nomes" / "corrigidos.json")
    assert corr["2888728"]["nome"] == "sabugueiro"
    assert all(c.get("fonte") for c in corr.values()), "cada correção diz de onde vem"
    json.dumps(corr)


def test_20_regioes_com_slugs_unicos():
    assert len(REGIOES) == 20 and len(TODAS) == 29
    assert len({s for s, _ in TODAS.values()}) == 29


def test_cliente_recua_quando_o_gbif_pede(monkeypatch):
    respostas = iter([429, 429, 200])

    class R:
        def __init__(self, c):
            self.status_code = c

        def json(self):
            return {"ok": True}

        def raise_for_status(self):
            raise AssertionError

    esperas = []
    monkeypatch.setattr(gbif.time, "sleep", lambda s: esperas.append(s))
    g = gbif.Gbif(intervalo=0)
    monkeypatch.setattr(g.s, "get", lambda *a, **k: R(next(respostas)))
    assert g.get("x") == {"ok": True}
    assert esperas[:2] == [30.0, 60.0]  # recuo exponencial


def test_cliente_desiste_com_erro_claro(monkeypatch):
    monkeypatch.setattr(gbif.time, "sleep", lambda s: None)
    g = gbif.Gbif(intervalo=0, tentativas=2)

    class R:
        status_code = 503

    monkeypatch.setattr(g.s, "get", lambda *a, **k: R())
    with pytest.raises(RuntimeError):
        g.get("x")


def test_escolher_nome_portugues():
    from nomes import escolher
    v = [{"vernacularName": "Toutinegra-de-barrete-preto", "language": "por", "source": "EUNIS Biodiversity Database"},
         {"vernacularName": "toutinegra-de-barrete", "language": "por", "source": "Catalogue of Life"},
         {"vernacularName": "Blackcap", "language": "eng", "source": "x"},
         {"vernacularName": "Sylvia atricapilla", "language": "por", "source": "x"}]
    assert escolher(v, "Sylvia atricapilla") == "toutinegra-de-barrete-preto"  # a EUNIS pesa mais
    assert escolher(v[2:], "Sylvia atricapilla") is None  # inglês e o científico disfarçado não servem
    v2 = [{"vernacularName": "Cartaxo comum", "language": "por", "source": "a"},
          {"vernacularName": "cartaxo-comum", "language": "por", "source": "b"},
          {"vernacularName": "cartaxo", "language": "por", "source": "c"}]
    assert escolher(v2, "Saxicola rubicola") == "cartaxo-comum"  # 2 fontes, grafia com hífen


def test_nomes_noutras_linguas():
    from linguas import escolher, forma, mais_dito, minusculas_es
    assert escolher("Turdus merula", "Turdus merula", ["mirlo", "mirlo común"]) == "mirlo"
    assert escolher("Curruca iberiae", "Sylvia iberiae", []) is None  # um sinónimo científico não é nome comum
    assert forma("Mirlo Común", "es") == "mirlo Común" and forma("great tit", "en") == "Great tit"
    assert mais_dito(["Lavandera Blanca", "Lavandera blanca", "Aguzanieves"], "Motacilla alba", "es").lower() == "lavandera blanca"
    assert mais_dito([], "Motacilla alba", "es") is None
    m = minusculas_es({"a": "lavandera Blanca", "b": "topillo de Cabrera", "c": "pico de Coral", "d": "serpiente coral"})
    assert m == {"a": "lavandera blanca", "b": "topillo de Cabrera", "c": "pico de coral", "d": "serpiente coral"}


def test_nome_de_dois_generos_nao_serve():
    from linguas import sem_ambiguos
    n = {"Arnica montana": "árnica", "Oenothera rosea": "Árnica", "Urtica urens": "ortiga", "Urtica dioica": "ortiga"}
    assert sem_ambiguos(n) == {"Urtica urens": "ortiga", "Urtica dioica": "ortiga"}
    assert sem_ambiguos(n, {"Arnica montana"})["Arnica montana"] == "árnica"


def test_textos_das_duas_linguas_batem_certo():
    import json
    from pathlib import Path
    es, en = (json.loads((Path(__file__).parents[1] / "linguas" / f"{g}.json").read_text(encoding="utf-8")) for g in ("es", "en"))
    assert es.keys() == en.keys() and len(es) > 1200
    assert all(v.strip() for d in (es, en) for v in d.values())


def test_zonas_de_aviso_cobrem_os_sitios_conhecidos():
    """Os contornos simplificados continuam a pôr cada terra na sua zona."""
    import json
    from pathlib import Path

    from zonas_avisos import PAISES, simplificar

    assert simplificar([(0, 0), (1, 0.001), (2, 0)]) == [(0, 0), (2, 0)]
    docs = Path(__file__).parent.parent / "docs" / "avisos"

    def dentro(anel, lat, lon):
        p, d = [(x / 1000, y / 1000) for x, y in zip(anel[::2], anel[1::2])], False
        for (x1, y1), (x2, y2) in zip(p, p[1:]):
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                d = not d
        return d

    for pais, lat, lon, codigo in [("ES", 42.23, -8.72, "ES215"), ("ES", 42.05, -8.64, "ES217"), ("ES", 42.21, -8.90, "ES849")]:
        z = json.loads((docs / f"{pais}.json").read_text(encoding="utf-8"))["zonas"]
        assert [c for c, q in z.items() if any(dentro(a, lat, lon) for a in q["p"])] == [codigo]
        assert z["ES849"]["mar"] == 1
    fr = json.loads((docs / "FR.json").read_text(encoding="utf-8"))["zonas"]
    assert [q["n"] for q in fr.values() if any(dentro(a, 45.76, 4.84) for a in q["p"])] == ["rhone"]
    assert {f.stem for f in docs.glob("*.json")} == set(PAISES) | {"BR"}  # os estados do Brasil (estados_br.py)
    br = json.loads((docs / "BR.json").read_text(encoding="utf-8"))["zonas"]
    assert [c for c, q in br.items() if any(dentro(a, -23.55, -46.63) for a in q["p"])] == ["br-sp"] and len(br) == 27


def test_facetas_vem_todas_pagina_a_pagina(monkeypatch):
    todas = [{"name": str(i), "count": 5000 - i} for i in range(2300)]
    g = gbif.Gbif(intervalo=0)
    monkeypatch.setattr(g, "get", lambda _, facetOffset, facetLimit, **k: {
        "count": 9, "facets": [{"counts": todas[facetOffset:facetOffset + facetLimit]}]})
    total, c = g.facetas("speciesKey", month=5)
    assert total == 9 and len(c) == 2300 and c[0] == ("0", 5000)
    monkeypatch.setattr(g, "get", lambda *_, **k: {"count": 9, "facets": [{"counts": todas[:1000]}]})
    with pytest.raises(RuntimeError):
        g.facetas("speciesKey")
    # já não há quem chegue ao mínimo: para sem pedir o resto
    pedidos = []
    monkeypatch.setattr(g, "get", lambda _, facetOffset, facetLimit, **k: pedidos.append(facetOffset) or {
        "count": 9, "facets": [{"counts": todas[facetOffset:facetOffset + facetLimit]}]})
    assert len(g.facetas("speciesKey", 4500)[1]) == 501 and pedidos == [0]
    # mais do que o GBIF deixa ver: falha em vez de cortar
    monkeypatch.setattr(g, "get", lambda _, facetOffset, **k: {
        "count": 9, "facets": [{"counts": [{"name": str(facetOffset + i), "count": 50} for i in range(1000)]}]})
    with pytest.raises(RuntimeError):
        g.facetas("speciesKey")


def test_wikidata_cortada_a_meio():
    """Um pedido grande volta com o JSON cortado: parte-se ao meio até passar, sem perder nem repetir nada."""
    class R:
        def __init__(self, n):
            self.n, self.status_code = n, 200

        def json(self):
            if self.n > 2:
                raise ValueError("cortado")
            return {"results": {"bindings": list(range(self.n))}}

    class S:
        pedidos = []

        def post(self, url, data, timeout):
            self.pedidos.append(data["query"])
            return R(len(data["query"]))

    s = S()
    assert len(gbif.wikidata(s, lambda lote: lote, list("abcdefg"), espera=0)) == 7
    assert "".join(q for q in map("".join, s.pedidos) if len(q) <= 2) == "abcdefg"


def test_brasil_a_parte(tmp_path):
    from montar import MAXIMO_BR
    from regioes import BRASIL, do_brasil, filtro
    assert do_brasil("../brutos_br") and do_brasil("../brutos_br/") and not do_brasil("../brutos")
    assert filtro("BRA.25_1") == {"country": "BR", "gadmLevel1Gid": "BRA.25_1"} and BRASIL["BRA.25_1"] == ("br-sp", "São Paulo")
    assert len({s for s, _ in BRASIL.values()}) == 27 and MAXIMO_BR >= 1000


def test_as_listas_do_brasil_ficam_fora_das_linguas(tmp_path):
    from linguas import regioes_de_ca
    (tmp_path / "regioes").mkdir()
    for n in ("lisboa", "br-sp"):
        (tmp_path / "regioes" / f"{n}.json").write_text("{}", encoding="utf-8")
    assert [f.stem for f in regioes_de_ca(tmp_path)] == ["lisboa"]


def test_nomes_do_brasil_peconhentos_certos_e_sem_ambiguos():
    from montar import nomes_br
    e = {str(i): {"cientifico": c, "nome": n} for i, (c, n) in enumerate([
        ("Bothrops moojeni", "bopeva"), ("Bothrops atrox", "caiçaca"), ("Xenodon merremii", "boipeva"), ("Micrurus frontalis", None),
        ("Oxyrhopus guibei", "coral"), ("Pierella nereis", "mariposa"), ("Neogene dynaeus", "mariposa"), ("Manihot carthagenensis", "manihot carthaginensis"),
        ("Philodryas patagoniensis", "papa-Rato"), ("Dermatonotus muelleri", "sapo-bode, sapo-boi"), ("Tityus serrulatus", "escorpião-amarelo")])}
    nomes_br(e)
    assert [x["nome"] for x in e.values()] == ["jararaca", "jararaca (caiçaca)", "boipeva", "coral-verdadeira", "falsa-coral", None, None, None,
                                               "papa-rato", "sapo-bode", "escorpião-amarelo"]
