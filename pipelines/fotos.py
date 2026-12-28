"""Fotografias das culturas e dos animais da pesca → docs/fotos.json, com autor e licença.

Uso: python fotos.py            (a partir da pasta pipelines; precisa de rede)

O ficheiro vem da Wikidata (P18, pela ligação ao GBIF, P846) ou de fotos_escolhidas.json, que ganha sempre: foi visto à mão.
O autor e a licença vêm da API do Wikimedia Commons. Sem autor ou licença livre, a fotografia não entra.

Uma escolha pode ser a lista [endereço, autor, licença] de uma fotografia do iNaturalist; a app até à 0.15 só abre as do Commons.

Formato: {"versao": 1, "especies": {gbif: [ficheiro, autor, licenca]}, "culturas": {id: [ficheiro, autor, licenca]}}
"""
import html
import json
import re
import sys
import time
from pathlib import Path

import requests

from especies import wikidata
from gbif import UA

DOCS = Path(__file__).parent.parent / "docs"
ESCOLHIDAS = Path(__file__).with_name("fotos_escolhidas.json")
# sem a GFDL: obriga a juntar o texto inteiro da licença
LIVRES = re.compile(r"^(CC0|CC BY(-SA)? \d|CC BY(-SA)?$|Public domain|PDM|No restrictions|Attribution|FAL|Copyrighted free use)", re.I)


def chaves(pesca, horta):
    """(gbif da pesca, {id da cultura: gbif})."""
    ks = {str(k) for k in pesca["por_especie"]}
    for t in pesca["tamanhos"] + pesca["interiores"]["especies"] + pesca["ludica"]["proibidas"]:
        ks |= {str(x["chave"]) for x in t["taxa"]}
    ks |= {str(e["gbif"]) for e in pesca["indice"]["especies"] + pesca["dieta"] + pesca["zonas"]["especies"]}
    ks |= {str(e["gbif"]) for e in pesca.get("peixes_br", {}).get("especies", [])}
    return ks, {c["id"]: str(c["gbif"]) if c.get("gbif") else None for c in horta["culturas"] + horta.get("culturas_br", [])}


def limpo(s):
    s = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()
    return s if len(s) <= 80 else s[:77].rstrip() + "…"


def creditos(ficheiros):
    s = requests.Session()
    s.headers["User-Agent"] = UA
    out, lista = {}, sorted(ficheiros)
    for i in range(0, len(lista), 40):
        for espera in (30, 60, 120, 0):
            r = s.get("https://commons.wikimedia.org/w/api.php", timeout=60, params={
                "action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo", "iiprop": "extmetadata",
                "iiextmetadatafilter": "Artist|LicenseShortName", "titles": "|".join("File:" + f for f in lista[i:i + 40])})
            if r.status_code != 429 or not espera:
                break
            time.sleep(max(espera, int(r.headers.get("Retry-After", 0) or 0)))  # pediram para abrandar
        r.raise_for_status()
        q = r.json()["query"]
        volta = {n["to"]: n["from"] for n in q.get("normalized", [])}
        for p in q["pages"]:
            m = (p.get("imageinfo") or [{}])[0].get("extmetadata", {})
            nome = volta.get(p["title"], p["title"]).removeprefix("File:")
            out[nome] = (limpo(m.get("Artist", {}).get("value")), limpo(m.get("LicenseShortName", {}).get("value")))
        time.sleep(3)
    return out


def montar(ks, culturas, wd, escolhidas, cred):
    def foto(f):
        if isinstance(f, list):  # do iNaturalist, que o Commons não tem: vem já com o endereço, o autor e a licença
            return f if LIVRES.match(f[2]) else None
        autor, lic = cred.get(f, ("", ""))
        return [f, autor, lic] if f and autor and LIVRES.match(lic) else None

    # uma escolha vazia tira a fotografia: a da Wikidata é de outra espécie
    esp = {k: foto(escolhidas["especies"].get(k, wd.get(k, {}).get("imagem"))) for k in sorted(ks, key=int)}
    cul = {c: foto(escolhidas["culturas"].get(c) or wd.get(k, {}).get("imagem")) for c, k in culturas.items()}
    return {"versao": 1, "especies": {k: v for k, v in esp.items() if v}, "culturas": {k: v for k, v in cul.items() if v}}


def main():
    ler = lambda n: json.loads((DOCS / n).read_text(encoding="utf-8"))
    ks, culturas = chaves(ler("pesca.json"), ler("horta.json"))
    esc = json.loads(ESCOLHIDAS.read_text(encoding="utf-8"))
    wd = wikidata(ks | {k for k in culturas.values() if k})
    fich = {d["imagem"] for d in wd.values() if d.get("imagem")} | {f for f in esc["especies"].values() if isinstance(f, str)} | set(esc["culturas"].values())
    d = montar(ks, culturas, wd, esc, creditos(fich - {""}))
    (DOCS / "fotos.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"pesca {len(d['especies'])}/{len(ks)} · culturas {len(d['culturas'])}/{len(culturas)}")
    print("sem fotografia:", sorted(ks - set(d["especies"])), sorted(set(culturas) - set(d["culturas"])))


if __name__ == "__main__":
    sys.exit(main())
