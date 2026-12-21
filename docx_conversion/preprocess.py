#!/usr/bin/env python3
"""Make a pandoc-friendly working copy of the manuscript .tex (the original is never modified).

usage: preprocess.py SRC_DIR OUT_TEX [BASENAME]
"""
import re
import sys
from pathlib import Path

src_dir = Path(sys.argv[1])
out = Path(sys.argv[2])
base = sys.argv[3] if len(sys.argv) > 3 else "AIms2_CHBR_R2"
tex = (src_dir / (base + ".tex")).read_text(encoding="utf-8")


def must_sub(pattern, repl, text, flags=0, count=1):
    new, n = re.subn(pattern, repl, text, count=count, flags=flags)
    if n == 0:
        raise SystemExit(f"pattern not found: {pattern[:60]!r}")
    return new


# --- 1. front matter: replace the hand-built title block by \title/\author/\date
m_title = re.search(r"\\newcommand\{\\mytitle\}\{\{\\Large \\textsc\{(.*?)\}\}\}", tex)
title = m_title.group(1)
m_ack = re.search(r"\\mytitle\\symbolfootnote\{(.*?)\}\n", tex, flags=re.S)
ack = m_ack.group(1)
m_corr = re.search(r"Irenaeus Wolff\\symbolfootnote\{(.*?)\} \\qquad", tex, flags=re.S)
corr = m_corr.group(1)
m_date = re.search(r"\{This version: (.*?)\}\n", tex)
date = m_date.group(1).replace(r"$^\text{th}$", r"\textsuperscript{th}")

front = (
    "\\title{" + title + "\\footnote{" + ack + "}}\n"
    "\\author{Irenaeus Wolff\\footnote{" + corr + "}\\\\ "
    "\\emph{Thurgau Institute of Economics (TWI) / University of Konstanz}"
    " \\and Lara Suraci\\\\ \\emph{DG Cities}}\n"
    "\\date{This version: " + date + "}\n"
)
tex = must_sub(
    r"\\thispagestyle\{empty\}\n\\begin\{center\}.*?\\end\{center\}\n",
    lambda m: front,
    tex,
    flags=re.S,
)
tex = tex.replace("\\title{\\mytitle}\n\\date{}\n", "")

# ordinal superscripts elsewhere (ethics section)
tex = tex.replace(r"$^\text{th}$", r"\textsuperscript{th}")

# --- 2. inline the appendix tables
app = (src_dir / "appendix_part1_part2_tables.tex").read_text(encoding="utf-8")
app = app.replace("*{10}{r}", "r" * 10)
app, n_h = re.subn(r"\\endfirsthead\n.*?\\endhead\n", "", app, flags=re.S)
assert n_h == 2, n_h
tex = must_sub(r"\\input\{appendix_part1_part2_tables\.tex\}", lambda m: app, tex)

# --- 3. Table 1: nested one-column tabulars (\tc) -> plain cells with line breaks
def untc(text):
    out_parts, i = [], 0
    while True:
        j = text.find("\\tc{", i)
        if j < 0:
            out_parts.append(text[i:])
            break
        out_parts.append(text[i:j])
        k, depth = j + 4, 1
        while depth:
            c = text[k]
            if c == "{" and text[k - 1] != "\\":
                depth += 1
            elif c == "}" and text[k - 1] != "\\":
                depth -= 1
            k += 1
        inner = text[j + 4 : k - 1]
        out_parts.append(inner.replace("\\\\", " TBLBRK "))
        i = k
    return "".join(out_parts)


start = tex.index("\\label{tab:primary_tests_summary}")
end = tex.index("\\end{table}", start)
block = tex[start:end]
block = must_sub(r"\\newcommand\{\\tc\}.*?\n", lambda m: "", block)
block = untc(block)
block = block.replace("{llll@{\\hspace{7pt}}l}", "{lllll}")
tex = tex[:start] + block + tex[end:]

# --- 4. figures: Word cannot embed PDF graphics -> use PNG renderings
tex, n = re.subn(r"(\\includegraphics\[[^\]]*\]\{[^}]*)\.pdf\}", r"\1.png}", tex)
assert n == 4, n

# --- 5. two adjacent footnotes: the superscript comma is typeset as math in the source
tex = tex.replace("}$^,$\\footnote{", "}\\textsuperscript{,}\\footnote{")

# the reference list is taken from the compiled .bbl, i.e. exactly what the PDF shows
from bbl2tex import convert as bbl_convert
ref_entries = bbl_convert((src_dir / (base + ".bbl")).read_text(encoding="utf-8"))
assert len(ref_entries) == 51, len(ref_entries)
# every cited key must have an entry in the .bbl (i.e. the .bbl is not stale)
cited = set()
for m_c in re.finditer(r"\\cite[a-z]*(?:\[[^\]]*\])*\{([^}]*)\}", tex):
    cited.update(k.strip() for k in m_c.group(1).split(","))
bbl_keys = set(re.findall(r"\\APACinsertmetastar \{%\n(.*?)\}", (src_dir / (base + ".bbl")).read_text(encoding="utf-8")))
assert cited == bbl_keys, (cited - bbl_keys, bbl_keys - cited)

# --- 6. reference list: marker paragraph that the Lua filter turns into the bibliography
tex = must_sub(
    r"\\bibliographystyle\{apacite7\}[^\n]*\n\\bibliography\{library\}",
    lambda m: "\\section*{References}\n\nREFLISTSTART\n\n" + "\n\n".join(ref_entries) + "\n\nREFLISTEND\n",
    tex,
)

# --- 7. marker for the start of the appendix (section lettering)
tex = must_sub(r"\\appendix\n", lambda m: "\nAPPENDIXSTARTPLACEHOLDER\n\n", tex)


# --- 8. Table 2: \cmidrule leaves its argument behind as text
tex = must_sub(r"\\cmidrule\(lr\)\{4-6\}\n", lambda m: "", tex)

# --- 9. citations written inside hand-typed parentheses (avoid doubled brackets)
n_before = tex.count("(\\citeyear{suraci_2024})")
assert n_before == 2, n_before
tex = tex.replace("(\\citeyear{suraci_2024})", "\\citeyearpar{suraci_2024}")
for lead in ("reported as a chapter in", "reported in"):
    old = "(" + lead + " \\citealp{suraci_2024})"
    assert tex.count(old) == 1, (lead, tex.count(old))
    tex = tex.replace(old, "\\citep[" + lead + "][]{suraci_2024}")
assert "\\citealp" not in tex and "\\citeyear{" not in tex

out.write_text(tex, encoding="utf-8")
print("wrote", out)
