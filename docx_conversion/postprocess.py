"""Final touches on the pandoc-built docx: rule lines inside tables, document properties."""
import re, sys, zipfile

src, dst = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(src)
parts = {n: zin.read(n) for n in zin.namelist()}
doc = parts["word/document.xml"].decode("utf-8")

LINE = '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000" />'
NONE = '<w:bottom w:val="nil" />'
TCPR = re.compile(r'<w:tcPr />|<w:tcPr>(<w:gridSpan w:val="\d+" />)</w:tcPr>')


def border_row(row, border, only=None):
    """Give the cells of a row (optionally only some cell indices) a bottom border."""
    idx = [-1]

    def repl(m):
        idx[0] += 1
        if only is not None and idx[0] not in only:
            return m.group(0)
        return "<w:tcPr>" + (m.group(1) or "") + "<w:tcBorders>" + border + "</w:tcBorders></w:tcPr>"

    n_tc = row.count("<w:tc>")
    new, n = TCPR.subn(repl, row)
    assert n == n_tc, (n, n_tc)          # every cell matched one of the two known shapes
    return new


def edit_table(tbl, plan):
    """plan: {row_index: (border, only_cells)}"""
    rows = re.findall(r"<w:tr>.*?</w:tr>", tbl, flags=re.S)
    assert "<w:tbl>" not in tbl[7:], "nested table"
    out = tbl
    for i, (border, only) in plan.items():
        new = border_row(rows[i], border, only)
        assert out.count(rows[i]) >= 1
        # replace the i-th row by position, not by content (rows may repeat)
        pos = -1
        for _ in range(i + 1):
            pos = out.index("<w:tr>", pos + 1)
        end = out.index("</w:tr>", pos) + len("</w:tr>")
        assert out[pos:end] == rows[i]
        out = out[:pos] + new + out[end:]
        rows[i] = new
    return out, len(rows)


tables = re.findall(r"<w:tbl>.*?</w:tbl>", doc, flags=re.S)
assert len(tables) == 5, len(tables)
plans = [
    {i: (LINE, None) for i in (1, 2, 3)},                                 # Table 1: rule between tests
    {0: (NONE, {0, 1, 2}), 1: (LINE, None)},                              # Table 2: spanning head + label row
    {i: (LINE, None) for i in range(2, 24, 2)},                           # Table 3: rule after each task (2 options)
    {i: (LINE, None) for i in range(8, 64, 8)},                           # Table 4: rule after each option set (8 options)
    {},                                                                   # Table 5
]
expected_rows = [5, 5, 25, 65, 4]
for tbl, plan, exp in zip(tables, plans, expected_rows):
    new, n_rows = edit_table(tbl, plan)
    assert n_rows == exp, (n_rows, exp)
    assert doc.count(tbl) == 1
    doc = doc.replace(tbl, new)
parts["word/document.xml"] = doc.encode("utf-8")

core = parts["docProps/core.xml"].decode("utf-8")
core, n = re.subn(r"<dc:creator>.*?</dc:creator>", "<dc:creator>Irenaeus Wolff; Lara Suraci</dc:creator>", core, flags=re.S)
assert n == 1
parts["docProps/core.xml"] = core.encode("utf-8")

with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for n in zin.namelist():
        zout.writestr(n, parts[n])
print("wrote", dst)
