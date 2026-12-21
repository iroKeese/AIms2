"""Convert the apacite .bbl (the reference list exactly as typeset in the PDF) to plain LaTeX paragraphs."""
import re


def read_group(s, i):
    """s[i] == '{' -> (content, index after closing brace)"""
    assert s[i] == "{", s[i : i + 30]
    depth, k = 1, i + 1
    while depth:
        c = s[k]
        if c == "\\":
            k += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        k += 1
    return s[i + 1 : k - 1], k


def jvnp(a):
    j, v, n, p = a
    out = "\\emph{" + j + "}"
    if v:
        out += ", \\emph{" + v + "}"
    if n:
        assert v
        out += "(" + n + ")"
    if p:
        out += ", " + p
    return out


def only_second(a):
    assert a[0].strip() == "", a
    return a[1]


def year(a):
    assert all(x.strip() == "" for x in a[1:]), a
    return "(" + a[0] + ")"


MACROS = {
    "APACinsertmetastar": (1, lambda a: ""),
    "PrintBackRefs": (1, lambda a: ""),
    "APACrefYearMonthDay": (3, year),
    "APACrefYear": (1, year),
    "APACrefatitle": (2, lambda a: a[1]),
    "APACrefbtitle": (2, lambda a: "\\emph{" + a[1] + "}"),
    "APACjournalVolNumPages": (4, jvnp),
    "APACaddressPublisher": (2, only_second),
    "APACaddressInstitution": (2, only_second),
    "APACbVolEdTR": (2, lambda a: "(" + only_second(a) + ")"),
    "APACtypeAddressSchool": (3, lambda a: "[" + a[0] + ", " + a[2] + "]"),
    "APAChowpublished": (1, lambda a: a[0]),
    "APACrefnote": (1, lambda a: a[0]),
    "doi": (1, lambda a: "\\url{https://doi.org/" + a[0] + "}"),
    "BBA": (0, lambda a: "\\&"),
    "BCBL": (0, lambda a: ","),
    "BCBT": (0, lambda a: ","),
    "BPBI": (0, lambda a: ".\\ "),
    "BIn": (0, lambda a: "In"),
    "BNUM": (0, lambda a: "No."),
    "BPhD": (0, lambda a: "Doctoral dissertation"),
    "BBOQ": (0, lambda a: ""),
    "BBCQ": (0, lambda a: ""),
    "CurrentBib": (0, lambda a: ""),
    "newblock": (0, lambda a: " "),
}
PASS = {"url", "ss", "emph"}  # left for pandoc


def expand(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        m = re.match(r"\\([A-Za-z]+)", s[i:])
        if not m:  # control symbol such as "\ ", "\&", '\"'
            out.append(s[i : i + 2])
            i += 2
            continue
        name = m.group(1)
        j = i + len(m.group(0))
        if name in ("begin", "end"):
            env, j = read_group(s, j)
            assert env in ("APACrefauthors", "APACrefDOI", "APACrefURL"), env
            i = j
            continue
        if name == "url":
            arg, j2 = read_group(s, j)
            out.append("\\url{" + arg + "}")
            i = j2
            continue
        if name in PASS:
            out.append(m.group(0))
            i = j
            continue
        if name not in MACROS:
            raise SystemExit("unknown macro in .bbl: \\" + name)
        nargs, fn = MACROS[name]
        while j < len(s) and s[j] in " \n":  # TeX skips blanks after a control word
            j += 1
        args = []
        if nargs == 0:
            if s[j : j + 2] == "{}":
                j += 2
        for _ in range(nargs):
            while s[j] in " \n":
                j += 1
            arg, j = read_group(s, j)
            args.append(expand(arg))
        out.append(fn(args))
        i = j
    return "".join(out)


def convert(bbl):
    body = bbl[bbl.index("\\bibitem") : bbl.index("\\end{thebibliography}")]
    entries = []
    for raw in body.split("\\bibitem")[1:]:
        raw = raw[raw.index("\\APACinsertmetastar") :]
        raw = re.sub(r"%\n\s*", "", raw)             # comment-terminated lines
        raw = re.sub(r"\s*\\unskip\\\s", " ", raw)   # "\unskip\ " = exactly one space
        raw = re.sub(r"\s*\n\s*", " ", raw)
        txt = expand(raw)
        txt = re.sub(r"\s+", " ", txt).strip()
        txt = txt.replace(" ,", ",")
        entries.append(txt)
    return entries


if __name__ == "__main__":
    import sys
    for e in convert(open(sys.argv[1], encoding="utf-8").read()):
        print(e, "\n")
