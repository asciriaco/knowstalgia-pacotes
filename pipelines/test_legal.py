"""As páginas legais existem nas três línguas, com as mesmas secções, publicadas tal como estão escritas."""
import re

from legal import LINGUAS, PAGINAS, RAIZ, ficheiro, pagina


def test_legal():
    for p in PAGINAS:
        seccoes = set()
        for l in LINGUAS:
            md = (RAIZ / "legal" / f"{p}.{l}.md").read_text(encoding="utf-8")
            seccoes.add((md.count("\n## "), md.count("\n- ")))
            h = (RAIZ / "docs/legal" / ficheiro(p, l)).read_text(encoding="utf-8")
            assert h == pagina(md, p, l), f"{p}.{l}: correr legal.py"
            assert "Almanact" in h and "appalmanact@gmail.com" in h
            for u in re.findall(r'href="([^":]+)"', h):
                assert (RAIZ / "docs/legal" / u).exists(), u
        assert len(seccoes) == 1, (p, seccoes)
