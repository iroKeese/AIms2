"""Build the Word template (styles, A4 page, page numbers) from pandoc's default reference.docx."""
import re, sys, zipfile

src, dst = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(src)
parts = {n: zin.read(n) for n in zin.namelist()}
styles = parts["word/styles.xml"].decode("utf-8")
FONT = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman" />'


def set_style(sid, new_inner):
    """Replace everything after <w:name .../> ... keep the opening tag and name."""
    global styles
    pat = re.compile(r'(<w:style [^>]*w:styleId="%s"[^>]*>\s*<w:name [^>]*/>)(.*?)(</w:style>)' % sid, re.S)
    assert pat.search(styles), sid
    styles = pat.sub(lambda m: m.group(1) + new_inner + m.group(3), styles, count=1)


# document defaults: Times New Roman 12 pt, British English
styles, n = re.subn(
    r"<w:rPrDefault>.*?</w:rPrDefault>",
    "<w:rPrDefault><w:rPr>" + FONT + '<w:sz w:val="24" /><w:szCs w:val="24" />'
    '<w:lang w:val="en-GB" w:eastAsia="en-US" w:bidi="ar-SA" /></w:rPr></w:rPrDefault>',
    styles, flags=re.S)
assert n == 1
styles, n = re.subn(r"<w:pPrDefault>.*?</w:pPrDefault>",
                    '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto" /></w:pPr></w:pPrDefault>',
                    styles, flags=re.S)
assert n == 1

set_style("BodyText", '<w:basedOn w:val="Normal" /><w:link w:val="BodyTextChar" /><w:qFormat />'
          '<w:pPr><w:spacing w:before="0" w:after="160" /></w:pPr>')
set_style("Compact", '<w:basedOn w:val="BodyText" /><w:qFormat />'
          '<w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto" /></w:pPr>')
set_style("Title", '<w:basedOn w:val="Normal" /><w:next w:val="BodyText" /><w:qFormat />'
          '<w:pPr><w:keepNext /><w:keepLines /><w:spacing w:before="480" w:after="360" /><w:jc w:val="center" /></w:pPr>'
          '<w:rPr><w:b /><w:bCs /><w:sz w:val="34" /><w:szCs w:val="34" /></w:rPr>')
set_style("Author", '<w:next w:val="BodyText" /><w:qFormat />'
          '<w:pPr><w:keepNext /><w:keepLines /><w:spacing w:before="0" w:after="200" /><w:jc w:val="center" /></w:pPr>')
set_style("Date", '<w:next w:val="BodyText" /><w:qFormat />'
          '<w:pPr><w:keepNext /><w:keepLines /><w:spacing w:before="120" w:after="240" /><w:jc w:val="center" /></w:pPr>'
          '<w:rPr><w:sz w:val="22" /><w:szCs w:val="22" /></w:rPr>')
set_style("AbstractTitle", '<w:basedOn w:val="Normal" /><w:next w:val="Abstract" /><w:qFormat />'
          '<w:pPr><w:keepNext /><w:keepLines /><w:spacing w:before="300" w:after="120" /><w:jc w:val="center" /></w:pPr>'
          '<w:rPr><w:b /><w:bCs /></w:rPr>')
set_style("Abstract", '<w:basedOn w:val="Normal" /><w:next w:val="BodyText" /><w:qFormat />'
          '<w:pPr><w:spacing w:before="0" w:after="160" /><w:ind w:left="567" w:right="567" /></w:pPr>'
          '<w:rPr><w:sz w:val="22" /><w:szCs w:val="22" /></w:rPr>')
set_style("Bibliography", '<w:basedOn w:val="Normal" /><w:next w:val="Bibliography" /><w:qFormat />'
          '<w:pPr><w:spacing w:before="0" w:after="120" /><w:ind w:left="720" w:hanging="720" /></w:pPr>')
for sid, lvl, size, before in (("Heading1", 0, 28, 480), ("Heading2", 1, 26, 320), ("Heading3", 2, 24, 240)):
    set_style(sid, '<w:basedOn w:val="Normal" /><w:next w:val="BodyText" /><w:uiPriority w:val="9" /><w:qFormat />'
              '<w:pPr><w:keepNext /><w:keepLines /><w:spacing w:before="%d" w:after="120" /><w:outlineLvl w:val="%d" /></w:pPr>'
              '<w:rPr><w:b /><w:bCs />%s<w:sz w:val="%d" /><w:szCs w:val="%d" /></w:rPr>'
              % (before, lvl, "<w:i /><w:iCs />" if lvl == 2 else "", size, size))
set_style("FootnoteText", '<w:basedOn w:val="Normal" /><w:next w:val="FootnoteText" /><w:uiPriority w:val="9" /><w:unhideWhenUsed /><w:qFormat />'
          '<w:pPr><w:spacing w:before="0" w:after="40" w:line="240" w:lineRule="auto" /></w:pPr>'
          '<w:rPr><w:sz w:val="20" /><w:szCs w:val="20" /></w:rPr>')
set_style("Caption", '<w:basedOn w:val="Normal" /><w:link w:val="BodyTextChar" />'
          '<w:pPr><w:spacing w:before="120" w:after="120" /></w:pPr>'
          '<w:rPr><w:sz w:val="22" /><w:szCs w:val="22" /></w:rPr>')
set_style("Table", '<w:basedOn w:val="TableNormal" /><w:semiHidden /><w:unhideWhenUsed /><w:qFormat />'
          '<w:rPr><w:sz w:val="20" /><w:szCs w:val="20" /></w:rPr>'
          '<w:tblPr><w:tblInd w:w="0" w:type="dxa" />'
          '<w:tblBorders><w:top w:val="single" w:sz="8" w:space="0" w:color="000000" />'
          '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000" /></w:tblBorders>'
          '<w:tblCellMar><w:top w:w="0" w:type="dxa" /><w:left w:w="80" w:type="dxa" />'
          '<w:bottom w:w="0" w:type="dxa" /><w:right w:w="80" w:type="dxa" /></w:tblCellMar></w:tblPr>'
          '<w:tblStylePr w:type="firstRow"><w:tcPr><w:vAlign w:val="bottom" />'
          '<w:tcBorders><w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000" /></w:tcBorders></w:tcPr></w:tblStylePr>')
set_style("Hyperlink", '<w:basedOn w:val="BodyTextChar" /><w:rPr><w:color w:val="0563C1" /></w:rPr>')
parts["word/styles.xml"] = styles.encode("utf-8")

# page: A4, 2.5 cm margins, centred page number in the footer
doc = parts["word/document.xml"].decode("utf-8")
assert 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"' in doc
assert doc.count("<w:sectPr />") == 1
doc = doc.replace(
    "<w:sectPr />",
    '<w:sectPr><w:footerReference w:type="default" r:id="rId90" />'
    '<w:pgSz w:w="11906" w:h="16838" />'
    '<w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" w:header="708" w:footer="708" w:gutter="0" />'
    "</w:sectPr>")
parts["word/document.xml"] = doc.encode("utf-8")

parts["word/footer1.xml"] = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
    '<w:p><w:pPr><w:jc w:val="center" /></w:pPr>'
    '<w:r><w:fldChar w:fldCharType="begin" /></w:r>'
    '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
    '<w:r><w:fldChar w:fldCharType="separate" /></w:r>'
    '<w:r><w:t>1</w:t></w:r>'
    '<w:r><w:fldChar w:fldCharType="end" /></w:r>'
    "</w:p></w:ftr>").encode("utf-8")
rels = parts["word/_rels/document.xml.rels"].decode("utf-8")
rels = rels.replace("</Relationships>",
                    '<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" '
                    'Id="rId90" Target="footer1.xml" /></Relationships>')
parts["word/_rels/document.xml.rels"] = rels.encode("utf-8")
ct = parts["[Content_Types].xml"].decode("utf-8")
ct = ct.replace("</Types>",
                '<Override PartName="/word/footer1.xml" '
                'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml" /></Types>')
parts["[Content_Types].xml"] = ct.encode("utf-8")

with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for n in zin.namelist() + ["word/footer1.xml"]:
        zout.writestr(n, parts[n])
print("wrote", dst)
