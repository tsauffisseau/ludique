"""Lecture minimale des tableaux MediaWiki (``{| ... |}``), juste assez pour des palmarès.

Ce que ça gère : légende (``|+``), en-têtes (``!``, ``!!``), cellules sur une ligne
(``||``) ou une par ligne, attributs de cellule (``style="..." | contenu``), ``rowspan``
et ``colspan``. Les tableaux imbriqués sont ignorés.

Le nettoyage (``clean``) transforme le wikitexte d'une cellule en texte simple.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

_REF_RE = re.compile(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", re.S | re.I)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_ATTR_RE = re.compile(r"""^\s*([\w-]+\s*=\s*("[^"]*"|'[^']*'|[^\s|]+)\s*)+$""")
_SECTION_RE = re.compile(r"^(={2,6})\s*(.*?)\s*\1\s*$")


@dataclass
class Cell:
    attrs: str
    text: str  # wikitexte brut

    def span(self, name: str) -> int:
        m = re.search(rf'{name}\s*=\s*"?(\d+)', self.attrs)
        return int(m.group(1)) if m else 1


@dataclass
class WikiTable:
    caption: str
    headers: list[str]
    rows: list[list[str]]  # wikitexte brut, rowspan / colspan déjà dépliés
    section: str  # titre de la sous-section la plus proche
    sections: tuple[str, ...]  # chemin complet des sections
    line_no: int


def _split_top(text: str, sep: str) -> list[str]:
    """Découpe sur ``sep`` hors de ``[[...]]`` et ``{{...}}``."""
    parts: list[str] = []
    buf: list[str] = []
    sq = cu = 0
    i = 0
    while i < len(text):
        two = text[i : i + 2]
        if two == "[[":
            sq += 1
        elif two == "]]" and sq:
            sq -= 1
        elif two == "{{":
            cu += 1
        elif two == "}}" and cu:
            cu -= 1
        if two in ("[[", "]]", "{{", "}}"):
            buf.append(two)
            i += 2
            continue
        if sq == 0 and cu == 0 and text.startswith(sep, i):
            parts.append("".join(buf))
            buf = []
            i += len(sep)
            continue
        buf.append(text[i])
        i += 1
    parts.append("".join(buf))
    return parts


def _cell(raw: str) -> Cell:
    """``style="x" | contenu`` -> Cell(attrs, contenu)."""
    pieces = _split_top(raw, "|")
    if len(pieces) > 1 and _ATTR_RE.match(pieces[0]):
        return Cell(pieces[0].strip(), "|".join(pieces[1:]).strip())
    return Cell("", raw.strip())


def _expand(raw_rows: list[list[Cell]]) -> list[list[str]]:
    """Déplie rowspan et colspan en une grille rectangulaire (par ligne)."""
    pending: dict[int, list] = {}  # colonne -> [lignes restantes, texte]
    grid: list[list[str]] = []
    for cells in raw_rows:
        out: list[str] = []
        carried = set(pending)  # colonnes héritées d'une ligne précédente
        queue = list(cells)
        col = 0
        while queue or any(c >= col for c in carried):
            if col in carried:
                left, text = pending[col]
                out.append(text)
                if left <= 1:
                    del pending[col]
                else:
                    pending[col][0] = left - 1
                col += 1
                continue
            if not queue:  # trou avant une colonne héritée plus à droite
                out.append("")
                col += 1
                continue
            cell = queue.pop(0)
            for _ in range(cell.span("colspan")):
                out.append(cell.text)
                if cell.span("rowspan") > 1:
                    pending[col] = [cell.span("rowspan") - 1, cell.text]
                col += 1
        grid.append(out)
    return grid


def parse_tables(wikitext: str) -> list[WikiTable]:
    text = _COMMENT_RE.sub("", _REF_RE.sub("", wikitext))
    tables: list[WikiTable] = []
    path: list[str] = []
    depth = 0
    cur: dict | None = None

    for no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        m = _SECTION_RE.match(stripped)
        if m and depth == 0:
            level = len(m.group(1)) - 1
            path[:] = path[: level - 1] + [clean(m.group(2))]
            continue

        if stripped.startswith("{|"):
            depth += 1
            if depth == 1:
                cur = {"caption": "", "headers": [], "rows": [], "row": None, "line": no}
            continue
        if depth == 0 or cur is None:
            continue
        if stripped.startswith("|}"):
            depth -= 1
            if depth == 0:
                if cur["row"]:
                    cur["rows"].append(cur["row"])
                tables.append(
                    WikiTable(
                        caption=clean(cur["caption"]),
                        headers=[clean(h.text) for h in cur["headers"]],
                        rows=_expand(cur["rows"]),
                        section=path[-1] if path else "",
                        sections=tuple(path),
                        line_no=cur["line"],
                    )
                )
                cur = None
            continue
        if depth > 1:  # tableau imbriqué : ignoré
            continue

        if stripped.startswith("|+"):
            cur["caption"] = _cell(stripped[2:]).text
        elif stripped.startswith("|-"):
            if cur["row"]:
                cur["rows"].append(cur["row"])
            cur["row"] = []
        elif stripped.startswith("!"):
            cells = [_cell(c) for c in _split_top(stripped[1:], "!!")]
            if not cur["rows"] and not cur["row"]:
                cur["headers"].extend(cells)
            else:  # en-tête de ligne (scope="row") : une cellule comme une autre
                cur["row"] = (cur["row"] or []) + cells
        elif stripped.startswith("|"):
            cells = [_cell(c) for c in _split_top(stripped[1:], "||")]
            cur["row"] = (cur["row"] or []) + cells
        elif stripped and cur["row"]:  # suite de la cellule précédente
            cur["row"][-1].text += "\n" + stripped
    return tables


# --------------------------------------------------------------------------- nettoyage

_FILE_RE = re.compile(r"\[\[(?:Datei|Fichier|File|Image|Bild):(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]", re.I)
_PERSON_RE = re.compile(r"\{\{PersonZelle\|([^|}]*)\|([^|}]*)(?:\|[^}]*)?\}\}")
_KEEP_LAST_RE = re.compile(  # {{lang|en|Titre}} -> Titre
    r"\{\{(?:lang|langue|nobr|nowrap|japonais|nihongo)\|(?:[^{}|]*\|)*([^{}|]*)\}\}", re.I
)
_LINK_PIPE_RE = re.compile(r"\[\[[^\[\]|]*\|([^\[\]]*)\]\]")
_LINK_RE = re.compile(r"\[\[([^\[\]]*)\]\]")
_TEMPLATE_RE = re.compile(r"\{\{[^{}]*\}\}")
_TAG_RE = re.compile(r"<[^>]+>")


def clean(text: str, keep_small: bool = False) -> str:
    """Wikitexte d'une cellule -> texte simple."""
    s = _FILE_RE.sub("", text)
    s = _PERSON_RE.sub(r"\1 \2", s)
    s = _KEEP_LAST_RE.sub(r"\1", s)
    if not keep_small:
        s = re.sub(r"<small>.*?</small>", "", s, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>", ", ", s, flags=re.I)
    s = _LINK_PIPE_RE.sub(r"\1", s)
    s = _LINK_RE.sub(r"\1", s)
    for _ in range(4):  # modèles imbriqués
        s, n = _TEMPLATE_RE.subn("", s)
        if not n:
            break
    s = s.replace("'''", "").replace("''", "")
    s = _TAG_RE.sub("", s)
    s = html.unescape(s).replace(" ", " ").replace(" ", " ")
    s = re.sub(r"\s+", " ", s)
    return s.strip(" ,;")
