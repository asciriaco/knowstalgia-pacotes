"""Cliente educado da API do GBIF: um pedido de cada vez, com intervalo, e espera crescente quando
o GBIF pede para abrandar.

⚠ O GBIF bloqueia («Too many API requests») quem dispara pedidos seguidos — aconteceu a 2026-10-13
com 20 pedidos sem pausa. Por isso: intervalo mínimo entre pedidos, User-Agent identificado, e
recuo exponencial nos 429/503.
"""
import time

import requests

API = "https://api.gbif.org/v1"
PAGINA = 1000  # o máximo de facetas que o GBIF dá de cada vez
OFFSET_MAX = 10000  # e até onde deixa avançar
UA = "Almanact/0.1 (almanaque natural, app nao-comercial)"


class Gbif:
    def __init__(self, intervalo=1.2, tentativas=8):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.intervalo = intervalo
        self.tentativas = tentativas
        self._ultimo = 0.0
        self.pedidos = 0

    def get(self, caminho, **params):
        espera = 30.0
        for n in range(self.tentativas):
            pausa = self.intervalo - (time.monotonic() - self._ultimo)
            if pausa > 0:
                time.sleep(pausa)
            self._ultimo = time.monotonic()
            try:
                r = self.s.get(f"{API}/{caminho}", params=params, timeout=300)
            except requests.RequestException:
                r = None
            self.pedidos += 1
            if r is not None and r.status_code == 200:
                return r.json()
            if r is not None and r.status_code not in (429, 500, 502, 503, 504):
                r.raise_for_status()
            estado = "sem resposta" if r is None else r.status_code
            print(f"  … GBIF {estado} em {caminho}: espero {espera:.0f} s", flush=True)
            time.sleep(espera)
            espera = min(espera * 2, 900)
        raise RuntimeError(f"GBIF não respondeu: {caminho} {params}")

    def facetas(self, campo, minimo=1, **filtros):
        """→ (total de ocorrências que cumprem os filtros, [(valor, contagem)] de quem tem pelo menos `minimo`)

        ⚠ Desde dezembro de 2026 o GBIF ignora `<campo>.facetLimit` (dava 10 espécies em vez de milhares) e não passa
        de 1000 por pedido: pede-se `facetLimit` e avança-se com `facetOffset` até vir uma página curta. O `facetOffset`
        também tem teto; se ainda houver mais para lá dele, falha em vez de devolver uma lista cortada.
        """
        contagens = {}
        for onde in range(0, OFFSET_MAX + 1, PAGINA):
            j = self.get("occurrence/search", limit=0, facet=campo, facetLimit=PAGINA, facetOffset=onde, **filtros)
            pagina = (j.get("facets") or [{}])[0].get("counts", [])
            novos = {c["name"]: c["count"] for c in pagina if c["name"] not in contagens}
            contagens |= novos
            if len(pagina) < PAGINA or pagina[-1]["count"] < minimo:
                return j["count"], [(k, n) for k, n in contagens.items() if n >= minimo]
            if not novos:
                raise RuntimeError(f"o GBIF repete a mesma página de {campo}: {filtros}")
        raise RuntimeError(f"{campo} não cabe no que o GBIF deixa ver: {filtros}")


def wikidata(sessao, consulta, lote, espera=20):
    """As linhas da resposta da Wikidata a `consulta(lote)`. Quando ela se cansa a meio, manda 200 com o JSON cortado: tenta
    outra vez e, se continuar, pergunta por metade de cada vez."""
    for tentativa in range(3):
        try:
            r = sessao.post("https://query.wikidata.org/sparql", data={"query": consulta(lote)}, timeout=120)
            if r.status_code == 200:
                return r.json()["results"]["bindings"]
        except (ValueError, requests.RequestException):
            if len(lote) > 1:
                break
        time.sleep(espera * (tentativa + 1))
    if len(lote) < 2:
        raise RuntimeError(f"a Wikidata não respondeu: {lote}")
    m = len(lote) // 2
    return wikidata(sessao, consulta, lote[:m], espera) + wikidata(sessao, consulta, lote[m:], espera)
