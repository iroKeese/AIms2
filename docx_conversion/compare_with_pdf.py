"""Word-level comparison of the PDF text with the .docx text (both as plain text).

usage: compare_with_pdf.py PDF.txt DOCX.txt [--all]

Figures, tables and footnotes sit at different places in the two files and the
displayed equation is written differently, so long moved blocks and purely numeric
differences are hidden unless --all is given. What remains should be limited to
the equation's notation and table headers repeated on continuation pages.
"""
import re, sys, unicodedata, difflib


def toks(path, pdf=False):
    s = open(path, encoding="utf8").read()
    s = unicodedata.normalize("NFKC", s)
    if pdf:
        s = s.replace("\x0c", "\n")
        s = re.sub(r"\n\s*\d{1,2}\s*\n", "\n", s)      # page numbers
    s = re.sub(r"[-\u2010\u2011]\s*\n\s*", "", s)        # line-end hyphens
    s = s.replace("-", "").replace("\u2010", "").replace("\u2011", "")
    s = s.lower()
    return re.findall(r"[a-zäöüßéóàñç]+|\d+(?:\.\d+)?|\.\d+", s)


a = toks(sys.argv[1], pdf=True)
b = toks(sys.argv[2])
show_all = "--all" in sys.argv
print(len(a), "words in the PDF,", len(b), "in the docx")
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
shown = 0
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    pa, pb = " ".join(a[i1:i2]), " ".join(b[j1:j2])
    if not show_all:
        if not re.search(r"[a-z]{3,}", pa + pb):
            continue                                  # numbers only (table cells reordered)
        if max(len(pa), len(pb)) > 60:
            continue                                  # moved float / footnote
    shown += 1
    ctx = " ".join(a[max(0, i1 - 4):i1])
    print(f"[{tag}] ...{ctx} | PDF: <{pa[:200]}> | DOCX: <{pb[:200]}>")
print(shown, "differences shown")
