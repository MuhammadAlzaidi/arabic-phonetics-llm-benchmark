#!/usr/bin/env python3
"""Build report_ar.docx (right-to-left MSA Word file) from report_ar.md with pandoc + XML post-processing.
Standard library only. Usage: python3 make_docx_ar.py [SRC.md] [OUT.docx]
"""
import os, re, shutil, subprocess, tempfile, zipfile

import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_default = os.path.join(ROOT, "report_ar.md") if os.path.exists(os.path.join(ROOT, "report_ar.md")) else os.path.join(ROOT, "report", "report_ar.md")
SRC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else _default
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.splitext(SRC)[0] + ".docx"
FONT, MONO = "Arial", "Courier New"
LRM = "\u200e"
HEAD_FILL, ACCENT = "E8EEF7", "1757AC"
TABLE_WIDTHS = []


def prep_markdown(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if re.match(r"\s*</?div", ln):
            i += 1; continue
        if ln.strip().startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i].strip()); i += 1
            rows = [r[1:-1].split("|") for r in block]
            body = [r for r in rows if not re.fullmatch(r"[\s:\-]+", "".join(r))]
            n = len(body[0])
            def clean(c): return re.sub(r"[*`\\]", "", c).strip()
            w = []
            for j in range(n):
                cells = [clean(r[j]) for r in body]
                longest_word = max(len(x) for c in cells for x in (c.split() or [""]))
                mean = sum(len(c) for c in cells) / len(cells)
                w.append(int(round(max(longest_word + 2, min(mean, 45), 6))))
            TABLE_WIDTHS.append(w)
            # pandoc derives relative column widths from the dashes when a row is longer than 72 chars
            sep = "|" + "|".join("-" * x for x in w) + "|"
            fixed = ["|" + "|".join(body[0]) + "|", sep] + ["|" + "|".join(r) + "|" for r in body[1:]]
            if max(len(x) for x in fixed) <= 72:   # force relative widths even for short tables
                fixed[0] = fixed[0] + " " * 0
                fixed.append("")
            out.extend(fixed)
            continue
        m = re.match(r"\s*(?:([-•])|(\d+)\.)\s+(.*)$", ln)
        if m and not ln.strip().startswith("---"):
            # lists as plain RTL paragraphs with a literal marker: renders on the right in Word and LibreOffice alike
            out.append('::: {custom-style="ListAr"}')
            while i < len(lines):
                m = re.match(r"\s*(?:([-•])|(\d+)\.)\s+(.*)$", lines[i])
                if not m:
                    break
                marker = "•" if m.group(1) else m.group(2) + "\\."
                out.append(f"{marker}\u00a0 {m.group(3)}"); out.append("")
                i += 1
            out.append(":::")
            continue
        out.append(ln); i += 1
    t = "\n".join(out)
    t = re.sub(r"(±\s?\d[\d.,]*\s?%?)", LRM + r"\1" + LRM, t)
    t = re.sub(r"(`[^`\n]+`)", LRM + r"\1" + LRM, t)               # code spans keep their own order        # "(±1%)" stays in order inside RTL text
    return t


def patch_styles(xml):
    rf = f'<w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:eastAsia="{FONT}" w:cs="{FONT}"/>'
    xml = re.sub(r"<w:rFonts[^>]*/>", rf, xml)
    # docDefaults: Arial 11 pt for both Latin and complex script, Arabic language for bidi text
    xml = re.sub(r"(<w:rPrDefault>\s*<w:rPr>)(.*?)(</w:rPr>)",
                 lambda m: m.group(1) + rf + '<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="en-US" w:bidi="ar-SA"/>' + m.group(3),
                 xml, count=1, flags=re.S)
    # every w:sz gets a matching w:szCs (Arabic text uses the complex-script size)
    xml = re.sub(r'<w:sz w:val="(\d+)"/>(?!<w:szCs)', r'<w:sz w:val="\1"/><w:szCs w:val="\1"/>', xml)
    # headings: bold for complex script too, accent colour
    xml = re.sub(r"<w:b/>(?!<w:bCs/>)", "<w:b/><w:bCs/>", xml)
    for sid in ("Heading1", "Heading2", "Heading3"):
        xml = re.sub(rf'(<w:style [^>]*w:styleId="{sid}".*?<w:color w:val=")[0-9A-Fa-f]+', rf"\g<1>{ACCENT}", xml, count=1, flags=re.S)
    # smaller text in tables, through the table style (rPr must precede tblPr inside w:style)
    xml = re.sub(r'(<w:style [^>]*w:styleId="Table"[^>]*>.*?)(<w:tblPr>)',
                 r'\1<w:rPr><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr>\2', xml, count=1, flags=re.S)
    # compact list paragraphs (literal markers), slightly indented on the start side
    xml = re.sub(r'(<w:style [^>]*w:styleId="ListAr"[^>]*>.*?)(<w:rPr>|</w:style>)',
                 r'\1<w:pPr><w:spacing w:before="0" w:after="60"/><w:ind w:left="360"/></w:pPr>\2', xml, count=1, flags=re.S)
    # code stays monospace
    for sid in ("SourceCode", "VerbatimChar"):
        xml = re.sub(rf'(<w:style [^>]*w:styleId="{sid}".*?)<w:rFonts[^>]*/>',
                     rf'\1<w:rFonts w:ascii="{MONO}" w:hAnsi="{MONO}" w:cs="{MONO}"/>', xml, count=1, flags=re.S)
    xml = re.sub(r'(<w:style [^>]*w:styleId="VerbatimChar".*?)<w:sz w:val="22" ?/>', r'\1<w:sz w:val="19"/><w:szCs w:val="19"/>', xml, count=1, flags=re.S)
    return xml


AR_CHARS = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")


def patch_document(xml):
    # code blocks are left-to-right
    xml = re.sub(r'(<w:pPr><w:pStyle w:val="SourceCode" ?/>)<w:bidi ?/>', r'\1<w:jc w:val="left"/>', xml)

    # runs without Arabic letters must not be forced right-to-left (keeps "items/", "p < 0.001", tags in order)
    def run(m):
        r = m.group(0)
        text = "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", r, re.S))
        return r if AR_CHARS.search(text) else re.sub(r"<w:rtl ?/>", "", r)
    xml = re.sub(r"<w:r>.*?</w:r>", run, xml, flags=re.S)
    # schema order: pStyle must come before numPr, otherwise Word/LibreOffice drop the paragraph's bidi flag
    xml = re.sub(r'<w:pPr><w:numPr>(.*?)</w:numPr><w:pStyle w:val="([^"]+)" ?/>',
                 r'<w:pPr><w:pStyle w:val="\2"/><w:numPr>\1</w:numPr>', xml)
    sect = re.search(r'<w:pgSz w:w="(\d+)".*?<w:pgMar[^>]*w:right="(\d+)"[^>]*w:left="(\d+)"', xml, re.S)
    content = int(sect.group(1)) - int(sect.group(2)) - int(sect.group(3)) if sect else 9360
    counter = iter(TABLE_WIDTHS)

    def table(m):
        t = m.group(0)
        w = next(counter, None)
        ncol = len(re.findall(r"<w:gridCol ", t))
        if not w or len(w) != ncol:
            w = [1] * ncol
        tot = sum(w); dx = [int(content * x / tot) for x in w]; dx[0] += content - sum(dx)
        look = re.search(r"<w:tblLook [^>]*/>", t)
        tblpr = ('<w:tblPr><w:tblStyle w:val="Table"/><w:bidiVisual/>'
                 f'<w:tblW w:w="{content}" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
                 + (look.group(0) if look else "") + "</w:tblPr>")
        t = re.sub(r"<w:tblPr>.*?</w:tblPr>", tblpr, t, count=1, flags=re.S)
        t = re.sub(r"<w:tblGrid>.*?</w:tblGrid>",
                   "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{d}"/>' for d in dx) + "</w:tblGrid>", t, count=1, flags=re.S)
        rows = re.findall(r"<w:tr[ >].*?</w:tr>", t, re.S)
        for ri, r in enumerate(rows):
            cells = re.findall(r"<w:tc>.*?</w:tc>", r, re.S)
            r2 = r
            for ci, c in enumerate(cells):
                body = re.sub(r"^<w:tc>(<w:tcPr ?/>|<w:tcPr>.*?</w:tcPr>)?", "", c, flags=re.S)
                shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{HEAD_FILL}"/>' if ri == 0 else ""
                if ri == 0:   # bold header text, inserted after rStyle/rFonts to keep schema order
                    body = re.sub(r"(<w:rPr>(?:<w:rStyle[^>]*/>)?(?:<w:rFonts[^>]*/>)?)", r"\1<w:b/><w:bCs/>", body)
                    body = body.replace("<w:r><w:t", "<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t")
                width = dx[ci] if ci < len(dx) else dx[-1]
                r2 = r2.replace(c, f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shd}</w:tcPr>' + body, 1)
            t = t.replace(r, r2, 1)
        return t
    xml = re.sub(r"<w:tbl>.*?</w:tbl>", table, xml, flags=re.S)
    return xml


def main():
    tmp = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(__file__)))
    try:
        md = os.path.join(tmp, "in.md")
        open(md, "w", encoding="utf-8").write(prep_markdown(open(SRC, encoding="utf-8").read()))
        raw = os.path.join(tmp, "raw.docx")
        subprocess.check_call(["pandoc", md, "-f", "markdown", "-o", raw,
                               "-M", "lang=ar-SA", "-M", "dir=rtl", "-M", "title-meta=تقرير اختبار النماذج اللغوية المحلية",
                               "--resource-path", os.path.dirname(SRC)])
        zin = zipfile.ZipFile(raw)
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename.endswith("/"):
                    continue
                data = zin.read(item.filename)
                if item.filename == "word/styles.xml":
                    data = patch_styles(data.decode("utf-8")).encode("utf-8")
                elif item.filename == "[Content_Types].xml":
                    t = data.decode("utf-8")
                    if 'Extension="png"' not in t:
                        t = re.sub(r"(<Types[^>]*>)", r'\1<Default Extension="png" ContentType="image/png"/>', t, count=1)
                    data = t.encode("utf-8")
                elif item.filename == "word/numbering.xml":
                    t = re.sub(r'w:nsid w:val="([0-9A-Fa-f]+)"', lambda m: f'w:nsid w:val="{m.group(1)[-8:].rjust(8, "0")}"', data.decode("utf-8"))
                    t = re.sub(r"(<w:lvl [^>]*>.*?<w:pPr>)(?!<w:bidi)", r"\1<w:bidi/>", t, flags=re.S)   # right-to-left list levels
                    data = t.encode("utf-8")
                elif item.filename == "word/document.xml":
                    data = patch_document(data.decode("utf-8")).encode("utf-8")
                zout.writestr(item, data)
        print("wrote", OUT, os.path.getsize(OUT), "bytes")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
