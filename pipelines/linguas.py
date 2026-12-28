"""Os textos e os nomes das espécies em espanhol e inglês: docs/linguas/{es,en}.json.

Uso: python linguas.py ../docs [quantas perguntar ao GBIF]

- `linguas/{es,en}.json` (português → tradução) é escrito à mão; um texto que lá não esteja aparece em português;
- os nomes das espécies vêm da Wikidata (CC0): o rótulo na língua, ou o nome comum (P1843). Sem nenhum, a app
  mostra o nome científico. Guardam-se em `nomes/linguas.json`, para só perguntar pelas espécies novas;
- onde a Wikidata não tem nome, pergunta-se ao GBIF, das espécies mais vistas para as menos (`nomes/linguas_gbif.json`).
  São muitas e o GBIF quer calma: cada corrida pergunta por algumas e a seguinte continua;
- `nomes/linguas_corrigidos.json`, à mão, manda em tudo: erros das duas fontes e espécies muito vistas que lá não têm nome.
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

from gbif import UA, Gbif, wikidata

RAIZ = Path(__file__).resolve().parents[1]
LINGUAS = ("es", "en")
LOTE = 200


def escolher(cientifico, rotulo, comuns):
    """O nome comum: o rótulo da Wikidata, se não for só o nome científico; senão o primeiro nome comum."""
    genero = cientifico.split(" ")[0].lower()
    for n in [rotulo, *comuns]:
        n = re.sub(r"\s+", " ", n or "").strip()
        if len(n) < 3 or len(n) > 60 or genero in n.lower() or n.lower() == cientifico.lower():
            continue
        if re.match(r"^[A-Z][a-z]+ [a-z]+$", n) and n.split(" ")[1] in cientifico.lower():
            continue  # um sinónimo científico
        return n
    return None


def forma(nome, lingua):
    """Em espanhol os nomes vão em minúsculas; em inglês também, menos os nomes próprios («European robin»)."""
    if not nome:
        return None
    if lingua == "es":
        return nome.lower() if nome.isupper() else nome[0].lower() + nome[1:]
    return nome[0].upper() + nome[1:]


def minusculas_es(nomes):
    """«lavandera Blanca» → «lavandera blanca», mas «topillo de Cabrera» fica: a seguir a «de» a maiúscula só cai se a
    mesma palavra aparecer em minúscula noutro nome («pico de Coral»)."""
    conhecidas = {p for n in nomes.values() for p in n.split(" ") if p.islower()}
    def uma(n):
        ps = n.split(" ")
        return " ".join(p.lower() if i == 0 or p.lower() in conhecidas or ps[i - 1].lower() not in ("de", "del") else p
                        for i, p in enumerate(ps))
    return {c: uma(n) for c, n in nomes.items()}


def sem_ambiguos(nomes, certos=()):
    """Tira os nomes que servem a géneros diferentes («árnica» em duas plantas engana): antes o científico.
    Os `certos` (emendados à mão) ficam."""
    generos = {}
    for c, n in nomes.items():
        generos.setdefault(n.lower(), set()).add(c.split(" ")[0])
    return {c: n for c, n in nomes.items() if c in certos or len(generos[n.lower()]) == 1}


def perguntar(cientificos):
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept": "application/sparql-results+json"})
    out, lista = {}, sorted(cientificos)
    for i in range(0, len(lista), LOTE):
        lote = lista[i:i + LOTE]
        consulta = lambda cs: f"""SELECT ?c ?les ?len ?n WHERE {{
  VALUES ?c {{ {" ".join(json.dumps(c, ensure_ascii=False) for c in cs)} }}
  ?item wdt:P225 ?c .
  OPTIONAL {{ ?item rdfs:label ?les FILTER(lang(?les) = "es") }}
  OPTIONAL {{ ?item rdfs:label ?len FILTER(lang(?len) = "en") }}
  OPTIONAL {{ ?item wdt:P1843 ?n FILTER(lang(?n) IN ("es", "en")) }}
}}"""
        bruto = {}
        for b in wikidata(s, consulta, lote):
            d = bruto.setdefault(b["c"]["value"], {"es": [None, []], "en": [None, []]})
            for g in LINGUAS:
                if f"l{g}" in b:
                    d[g][0] = d[g][0] or b[f"l{g}"]["value"]
            if "n" in b and b["n"]["value"] not in d[b["n"]["xml:lang"]][1]:
                d[b["n"]["xml:lang"]][1].append(b["n"]["value"])
        for c in lote:
            d = bruto.get(c, {"es": [None, []], "en": [None, []]})
            out[c] = {g: forma(escolher(c, d[g][0], sorted(d[g][1], key=len)), g) for g in LINGUAS}
        print(f"  Wikidata {min(i + LOTE, len(lista))}/{len(lista)}", flush=True)
        time.sleep(1)
    return out


def mais_dito(nomes, cientifico, lingua):
    """Dos nomes que o GBIF junta de várias listas, o que mais listas repetem; no empate, o mais curto."""
    votos = {}
    for n in nomes:
        n = forma(escolher(cientifico, n.split(",")[0].split("(")[0], []), lingua)
        if n:
            votos.setdefault(n.lower(), []).append(n)
    if not votos:
        return None
    return max(votos.values(), key=lambda v: (len(v), -len(v[0]), v[0]))[0]


def regioes_de_ca(docs):
    """As de Portugal e da raia. As do Brasil ficam de fora: são milhares de espécies num ficheiro que toda a gente
    descarrega; em espanhol e em inglês, lá, mostra-se o nome científico."""
    return [f for f in (docs / "regioes").glob("*.json") if not f.name.startswith("br-")]


def completar(docs, nomes, quantas):
    """Pergunta ao GBIF pelas espécies sem nome numa das línguas."""
    f = RAIZ / "nomes" / "linguas_gbif.json"
    vistos = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    vistas, chave = {}, {}
    for reg in regioes_de_ca(docs):
        for e in json.loads(reg.read_text(encoding="utf-8"))["especies"]:
            vistas[e[2]] = vistas.get(e[2], 0) + sum(e[6])
            chave[e[2]] = e[0]
    faltam = [c for c in sorted(vistas, key=lambda c: (-vistas[c], c))
              if c in nomes and c not in vistos and not all(nomes[c].get(g) for g in LINGUAS)]
    print(f"GBIF: {len(faltam)} por perguntar, agora {min(quantas, len(faltam))}", flush=True)
    api = Gbif(intervalo=1.0)
    for n, c in enumerate(faltam[:quantas], 1):
        lidos = api.get(f"species/{chave[c]}/vernacularNames", limit=500)["results"]
        vistos[c] = {g: mais_dito([x["vernacularName"] for x in lidos if x.get("language") == cod], c, g)
                     for g, cod in (("es", "spa"), ("en", "eng"))}
        if n % 50 == 0 or n == min(quantas, len(faltam)):
            f.write_text(json.dumps(vistos, ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8")
            print(f"  GBIF {n}", flush=True)
    return {c: {g: nomes[c].get(g) or vistos.get(c, {}).get(g) for g in LINGUAS} for c in nomes}


def cientificos(docs):
    """Todas as espécies que a app pode mostrar."""
    s = set()
    for f in regioes_de_ca(docs):
        s |= {e[2] for e in json.loads(f.read_text(encoding="utf-8"))["especies"] if e[2]}
    for e in json.loads((docs / "saberes.json").read_text(encoding="utf-8"))["especies"].values():
        s.add(e["cientifico"])
    return {c for c in s if re.match(r"^[A-Z][a-z-]+ [a-z-]+", c)}


def main():
    docs = Path(sys.argv[1])
    guardado = RAIZ / "nomes" / "linguas.json"
    nomes = json.loads(guardado.read_text(encoding="utf-8")) if guardado.exists() else {}
    todas = cientificos(docs)
    faltam = todas - set(nomes)
    print(f"{len(todas)} espécies, {len(faltam)} por perguntar", flush=True)
    if faltam:
        nomes.update(perguntar(faltam))
        guardado.write_text(json.dumps(nomes, ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8")
    nomes = completar(docs, nomes, int(sys.argv[2]) if len(sys.argv) > 2 else 600)
    certos = json.loads((RAIZ / "nomes" / "linguas_corrigidos.json").read_text(encoding="utf-8"))
    for c, d in certos.items():
        nomes[c] = {**nomes.get(c, {}), **{g: forma(n, g) for g, n in d.items()}}
    (docs / "linguas").mkdir(exist_ok=True)
    for g in LINGUAS:
        textos = json.loads((RAIZ / "linguas" / f"{g}.json").read_text(encoding="utf-8"))
        n = {c: nomes[c][g] for c in sorted(todas) if nomes.get(c, {}).get(g)}
        if g == "es":
            n = minusculas_es(n)
        n = sem_ambiguos(n, certos)
        d = docs / "linguas" / f"{g}.json"
        d.write_text(json.dumps({"versao": 1, "textos": textos, "nomes": n}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{g}: {len(textos)} textos, {len(n)} de {len(todas)} espécies com nome, {d.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
