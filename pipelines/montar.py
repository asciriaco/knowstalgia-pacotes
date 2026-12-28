"""Monta os pacotes de região que a app descarrega: um JSON por região, servido pelo GitHub Pages.

Uso: python montar.py <pasta_brutos> <pasta_docs> [cache_dos_nomes]

Formato (versão 1) de docs/regioes/<regiao>.json:
  {"versao": 1, "regiao": "lisboa", "nome": "Lisboa", "gerado": "AAAA-MM-DD",
   "totais": [12 inteiros: observações de todas as espécies em cada mês — o esforço de observação],
   "especies": [[gbif, nome_pt, cientifico, grupo, iucn, imagem, [12 contagens]], ...]}   (por ordem de observações)

JSON e não SQLite (como previa a arquitectura) porque o sqflite não funciona na versão web da app.
"""
import datetime
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote  # especies.json antigos têm o nome do ficheiro do Commons codificado

from regioes import do_brasil

MAXIMO_BR = 3000  # espécies por estado do Brasil: São Paulo passava das 7000, e a app não precisa das mais raras
LIMIAR_REGIAO = 5  # observações da espécie na região (todos os meses) para entrar no pacote
MINIMO_ESPECIES = 500  # abaixo disto numa região, os dados vieram estragados
MINIMO_BR = 300  # Sergipe, o estado com menos registos, tem 484
FONTES = ("Observações: GBIF.org (CC BY 4.0 / CC0 / CC BY-NC, por registo; uso não-comercial). "
          "Nomes e fotografias: Wikidata (CC0) e Wikimedia Commons (licença de cada ficheiro).")


def minuscula(nome):
    """A Wikidata escreve «Felosa-comum», o GBIF «estorninho-comum»: na app vão todos como nos guias de campo.
    Um nome com as maiúsculas trocadas («fAVA-DE-ÁGUA», do GBIF) vai todo em minúsculas."""
    if not nome:
        return nome
    if re.search(r"[a-zà-ÿ][A-ZÀ-Þ]", nome):  # minúscula colada a maiúscula na mesma palavra
        return nome.lower()
    return nome[0].lower() + nome[1:]


def carregar_corrigidos(f):
    """Nomes corrigidos à mão, cada um com a fonte (nomes/corrigidos.json): ganham a tudo o resto."""
    return json.loads(Path(f).read_text(encoding="utf-8")) if Path(f).exists() else {}


def nome_portugues(nome, cientifico):
    """O nome, se for mesmo português: a Wikidata às vezes põe no rótulo PT o científico em minúsculas
    («datura stramonium») ou só o género («Smyrnium»). Nesses casos não há nome — e o GBIF pode dar um."""
    if not nome:
        return None
    n, c = nome.strip(), (cientifico or "").strip()
    if n.lower() == c.lower():
        return None
    # o género escrito como em latim («Calluna») não é nome; «malva», em minúsculas, é
    return None if n == c.split(" ")[0] else nome


# Peçonhentos do Brasil: o nome do género vem dos materiais do Ministério da Saúde e do Instituto Vital Brazil (guia de bolso).
# O GBIF chamava «bopeva» (cobra inofensiva) a uma jararaca e «coral» às falsas-corais.
PECONHENTOS_BR = {"Bothrops": "jararaca", "Bothrocophias": "jararaca", "Crotalus": "cascavel", "Lachesis": "surucucu-pico-de-jaca",
                  "Micrurus": "coral-verdadeira", "Loxosceles": "aranha-marrom", "Phoneutria": "armadeira", "Lonomia": "taturana"}
ESPECIES_BR = {"Bothrops atrox": "jararaca (caiçaca)", "Bothrops alternatus": "jararaca (urutu)", "Bothrops jararacussu": "jararacuçu"}
FALSAS_CORAIS = {"Oxyrhopus", "Erythrolamprus", "Anilius", "Apostolepis"}


def nomes_br(especies):
    """Arruma os nomes do Brasil: os peçonhentos certos, um só nome por espécie e nenhum que sirva a géneros diferentes."""
    from linguas import sem_ambiguos
    nomes, certos = {}, set()
    for e in especies.values():
        c = e.get("cientifico") or ""
        g, n = c.split(" ")[0], nome_portugues(e.get("nome"), c)
        certo = ESPECIES_BR.get(c) or PECONHENTOS_BR.get(g)
        if not certo and g in FALSAS_CORAIS and n and "coral" in n.lower():
            certo = "falsa-coral"
        if not certo and g == "Tityus" and not n:
            certo = "escorpião"
        if certo:
            certos.add(c)
            nomes[c] = certo
        elif n:
            n = re.split(r"[,;/(]", n)[0].strip()
            ps = n.split(" ")
            n = " ".join(p if i and ps[i - 1].lower() in ("de", "do", "da", "dos", "das") else p.lower() for i, p in enumerate(ps))
            # «manihot carthaginensis», «liophis reginae»: latim, não é nome
            if n and not (len(ps) > 1 and (ps[0].lower() == g.lower() or ps[-1].lower() == c.split(" ")[-1].lower())):
                nomes[c] = n
    nomes = sem_ambiguos(nomes, certos)
    for e in especies.values():
        e["nome"] = nomes.get(e.get("cientifico") or "")


def pacote_regiao(feno, especies, limiar=LIMIAR_REGIAO):
    meses = feno["meses"]
    totais = [meses[str(m)]["total"] for m in range(1, 13)]
    linhas = []
    for k, e in especies.items():
        contagens = [meses[str(m)]["especies"].get(k, 0) for m in range(1, 13)]
        if sum(contagens) >= limiar:
            linhas.append([int(k), minuscula(nome_portugues(e.get("nome"), e.get("cientifico"))), e.get("cientifico"), e.get("grupo"), e.get("iucn"),
                           unquote(e["imagem"]) if e.get("imagem") else None, contagens])
    linhas.sort(key=lambda l: -sum(l[6]))
    return {"versao": 1, "regiao": feno["regiao"], "nome": feno["nome"],
            "gerado": datetime.date.today().isoformat(), "fontes": FONTES, "totais": totais, "especies": linhas}


def main():
    brutos, docs = Path(sys.argv[1]), Path(sys.argv[2])
    especies = json.loads((brutos / "especies.json").read_text(encoding="utf-8"))
    if len(sys.argv) > 3 and Path(sys.argv[3]).exists():  # os nomes do GBIF (nomes.py), mesmo a meio
        vern = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
        for k, e in especies.items():
            e["nome"] = nome_portugues(e.get("nome"), e.get("cientifico"))
            if not e.get("nome") and vern.get(k):
                e["nome"] = vern[k]
    br = do_brasil(brutos)
    if br:
        nomes_br(especies)
    minimo = MINIMO_BR if br else MINIMO_ESPECIES
    # a Wikidata e o GBIF erram às vezes («caneleiro» para o sabugueiro): a correção, com fonte, ganha. Só os nomes de cá.
    for k, c in {}.items() if br else carregar_corrigidos(Path(__file__).resolve().parents[1] / "nomes" / "corrigidos.json").items():
        if k in especies:
            especies[k]["nome"] = c["nome"]
    print(f"{sum(1 for e in especies.values() if e.get('nome'))} de {len(especies)} espécies com nome português",
          flush=True)
    (docs / "regioes").mkdir(parents=True, exist_ok=True)
    # o índice é um só: ficam as regiões que não são desta corrida (Portugal e a raia, ou o Brasil)
    antigo = docs / "indice.json"
    indice = [r for r in (json.loads(antigo.read_text(encoding="utf-8"))["regioes"] if antigo.exists() else [])
              if r["regiao"].startswith("br-") != br]
    for f in sorted(brutos.glob("fenologia_*.json")):
        feno = json.loads(f.read_text(encoding="utf-8"))
        p = pacote_regiao(feno, especies)
        if br:
            p["especies"] = p["especies"][:MAXIMO_BR]
        # a região mais pobre (Viseu) tem milhares de espécies: muito menos é o GBIF a falhar, não a natureza.
        # Falha alto em vez de publicar um pacote vazio por cima do bom.
        if len(p["especies"]) < minimo:
            raise SystemExit(f"{p['nome']}: só {len(p['especies'])} espécies — abaixo de {minimo}, nada publicado")
        destino = docs / "regioes" / f"{p['regiao']}.json"
        destino.write_text(json.dumps(p, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tam = destino.stat().st_size
        indice.append({"regiao": p["regiao"], "nome": p["nome"], "especies": len(p["especies"]), "bytes": tam})
        print(f"{p['nome']:18} {len(p['especies']):5} espécies · {tam / 1024:6.0f} KB", flush=True)
    (docs / "indice.json").write_text(json.dumps(
        {"versao": 1, "gerado": datetime.date.today().isoformat(), "fontes": FONTES, "regioes": sorted(indice, key=lambda r: r["regiao"])},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (docs / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    main()
