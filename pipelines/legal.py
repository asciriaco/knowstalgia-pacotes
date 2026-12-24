"""Os textos legais (legal/*.md) → docs/legal/*.html, a que a app e a Play Store apontam.

Uso: python legal.py     (a partir da pasta pipelines)
⚠ Os endereços não podem mudar: estão na app instalada e na ficha da loja."""
import html
import re
from pathlib import Path

RAIZ = Path(__file__).parent.parent
PAGINAS = ("privacidade", "termos", "apagar-conta")
LINGUAS = {"pt": "Português", "es": "Español", "en": "English"}
CSS = """body{margin:0;background:#faf6ec;color:#2f3437;font:17px/1.6 system-ui,sans-serif}main{max-width:42rem;margin:auto;padding:1.5rem 1.25rem 4rem}
h1{font-size:1.7rem;line-height:1.25;margin:1rem 0 .25rem}h2{font-size:1.2rem;margin:2rem 0 .5rem}a{color:#7a4f00}
nav{display:flex;flex-wrap:wrap;gap:.25rem 1rem;font-size:.95rem}.data{color:#5b6468;margin-top:0}li{margin:.35rem 0}"""


def ficheiro(p, l):
    return f"{p}.html" if l == "pt" else f"{p}-{l}.html"


def linha(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)


def pagina(md, p, l):
    titulo, data, *resto = md.strip().split("\n")
    assert titulo.startswith("# ") and data
    corpo, lista = [], False
    for x in resto:
        if x.startswith("- ") != lista:
            corpo.append("</ul>" if lista else "<ul>")
            lista = not lista
        if x.startswith("- "):
            corpo.append(f"<li>{linha(x[2:])}</li>")
        elif x.startswith("## "):
            corpo.append(f"<h2>{linha(x[3:])}</h2>")
        elif x.strip():
            corpo.append(f"<p>{linha(x)}</p>")
    if lista:
        corpo.append("</ul>")
    nav = "".join(f'<a href="{ficheiro(p, k)}" lang="{k}" hreflang="{k}">{n}</a>' for k, n in LINGUAS.items() if k != l)
    return (f'<!DOCTYPE html>\n<html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            f'initial-scale=1"><title>{html.escape(titulo[2:])}</title><style>{CSS}</style></head><body><main><nav>{nav}</nav>'
            f'<h1>{linha(titulo[2:])}</h1><p class="data">{linha(data)}</p>\n' + "\n".join(corpo) + "\n</main></body></html>\n")


def main():
    saida = RAIZ / "docs" / "legal"
    saida.mkdir(exist_ok=True)
    for p in PAGINAS:
        for l in LINGUAS:
            md = (RAIZ / "legal" / f"{p}.{l}.md").read_text(encoding="utf-8")
            (saida / ficheiro(p, l)).write_text(pagina(md, p, l), encoding="utf-8", newline="\n")
    print(len(PAGINAS) * len(LINGUAS), "páginas em", saida)


if __name__ == "__main__":
    main()
