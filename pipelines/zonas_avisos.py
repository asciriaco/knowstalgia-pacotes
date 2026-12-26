"""Os contornos das zonas de aviso do MeteoAlarm, para a app saber que avisos valem num sítio fora de Portugal.

Uso: python zonas_avisos.py <geocodes.json do MeteoAlarm> <docs/avisos>

Só os países cujos avisos trazem o código EMMA_ID em todas as zonas (visto a 2026-12-26), e a França, que traz outro código
mas os nomes dos departamentos: aí a zona leva o nome em «n». Os contornos vão simplificados a cerca de
1 km, por isso a app conta também as zonas a menos de 2 km. As zonas do mar de Espanha chamam-se «Costa - …».
Fonte: EUMETNET – MeteoAlarm (https://meteoalarm.org), ficheiros para quem redistribui os avisos.
"""
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

PAISES = ["AT", "BA", "DE", "ES", "FI", "FR", "GR", "IE", "IS", "IT", "LT", "ME", "PL", "RS", "SK"]
TOLERANCIA = 0.01  # graus


def simplificar(p, tol=TOLERANCIA):
    """Douglas-Peucker, sem recursão."""
    fica, pilha = {0, len(p) - 1}, [(0, len(p) - 1)]
    while pilha:
        a, b = pilha.pop()
        (x1, y1), (x2, y2) = p[a], p[b]
        k = math.cos(math.radians(y1))
        dx, dy = (x2 - x1) * k, y2 - y1
        c2, pior, onde = dx * dx + dy * dy, 0, None
        for i in range(a + 1, b):
            x, y = (p[i][0] - x1) * k, p[i][1] - y1
            t = max(0, min(1, (x * dx + y * dy) / c2)) if c2 else 0
            d = math.hypot(x - t * dx, y - t * dy)
            if d > pior:
                pior, onde = d, i
        if pior > tol:
            fica.add(onde)
            pilha += [(a, onde), (onde, b)]
    return [p[i] for i in sorted(fica)]


def aneis(g):
    """Só os contornos de fora: um buraco a mais dá um aviso a mais, nunca um a menos."""
    if g["type"] == "Polygon":
        return [g["coordinates"][0]]
    return [q[0] for q in g["coordinates"]]


def so_letras(s):
    return re.sub("[^a-z]", "", unicodedata.normalize("NFD", s.lower()))


def zona(f):
    out = []
    for a in aneis(f["geometry"]):
        a = [(x[0], x[1]) for x in a]
        m = len(a) // 2  # o anel fecha em si: parte-se em dois para haver linha de base
        s = simplificar(a[: m + 1])[:-1] + simplificar(a[m:])
        if len(s) < 4:  # ilhota mais pequena do que a tolerância: fica um quadrado à volta
            xs, ys = [x for x, _ in a], [y for _, y in a]
            s = [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys)), (min(xs), min(ys))]
        out.append([round(c * 1000) for p in s for c in p])
    z = {"p": out}
    if f["properties"]["name"].startswith("Costa - "):
        z["mar"] = 1
    if f["properties"]["country"] == "FR":
        z["n"] = so_letras(f["properties"]["name"])
    return z


def main():
    fs = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["features"]
    saida = Path(sys.argv[2])
    saida.mkdir(parents=True, exist_ok=True)
    for pais in PAISES:
        z = {f["properties"]["code"]: zona(f) for f in fs if f["properties"]["country"] == pais}
        t = json.dumps({"fonte": "EUMETNET – MeteoAlarm", "zonas": z}, separators=(",", ":"), ensure_ascii=False)
        (saida / f"{pais}.json").write_text(t, encoding="utf-8", newline="\n")
        print(pais, len(z), "zonas", len(t) // 1024, "KB")


if __name__ == "__main__":
    main()
