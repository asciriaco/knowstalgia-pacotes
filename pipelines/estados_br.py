"""docs/avisos/BR.json: os contornos dos 26 estados do Brasil e do Distrito Federal, para saber de qual é um sítio.
Fonte: IBGE, malha municipal, qualidade mínima (dados públicos, citando o IBGE).
Uso: python estados_br.py ../docs/avisos/BR.json"""
import json
import sys
from pathlib import Path

import requests

from gbif import UA
from regioes import BRASIL, sem_acentos

URL = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/vnd.geo+json&qualidade=intermediaria&intrarregiao=UF"
NOMES = "https://servicodados.ibge.gov.br/api/v1/localidades/estados"


def area(a):
    return abs(sum(a[i] * a[i + 3] - a[i + 2] * a[i + 1] for i in range(0, len(a) - 3, 2))) / 2


def main():
    h = {"User-Agent": UA}
    slug = {sem_acentos(n): s for s, n in BRASIL.values()}
    nomes = {str(e["id"]): slug[sem_acentos(e["nome"])] for e in requests.get(NOMES, headers=h, timeout=60).json()}
    zonas = {}
    for f in requests.get(URL, headers=h, timeout=120).json()["features"]:
        g = f["geometry"]
        pol = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        aneis = [[round(v * 1000) for p in x[0] for v in p] for x in pol]
        maior = max(map(area, aneis))
        # as ilhotas da costa não mudam a escolha do estado; Fernando de Noronha e as ilhas grandes ficam
        zonas[nomes[f["properties"]["codarea"]]] = {"p": [a for a in aneis if area(a) > 100 or area(a) == maior]}
    assert set(zonas) == set(nomes.values()) and len(zonas) == 27
    Path(sys.argv[1]).write_text(json.dumps({"fonte": "IBGE", "zonas": dict(sorted(zonas.items()))}, separators=(",", ":")), encoding="utf-8")
    print(len(zonas), "estados,", Path(sys.argv[1]).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
