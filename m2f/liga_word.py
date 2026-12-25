"""La guía del máster en Word (.docx), con la misma maqueta que el PDF: portada, dos columnas y las mismas fuentes, incrustadas. Sin dependencias."""
import datetime, io, os, re, uuid, zipfile
from xml.sax.saxutils import escape

from . import liga_doc as ld, liga_param as lp
from .liga_pdf import ARCHIVOS, _dir

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
CAB = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
ANCHO, CALLE = 10066, 340                      # caja y calle, en veinteavos de punto
COL = (ANCHO - CALLE) // 2
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; T = "application/vnd.openxmlformats-officedocument.wordprocessingml."


def _runs(t, extra=""):
    o = []
    for m in re.finditer(r"\*\*(.+?)\*\*|\*(?=\S)(.+?)(?<=\S)\*|([^*]+|\*)", str(t if t is not None else ""), re.S):
        neg, cur, nor = m.groups(); pr = ("<w:b/>" if neg else "<w:i/>" if cur else "") + extra
        for j, l in enumerate((neg or cur or nor).split("\n")):
            l = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", l)
            o.append(f"<w:r>{f'<w:rPr>{pr}</w:rPr>' if pr else ''}{'<w:br/>' if j else ''}<w:t xml:space=\"preserve\">{escape(l)}</w:t></w:r>")
    return "".join(o)


def _par(t, estilo=None, ppr="", extra=""):
    if estilo and (estilo == "Title" or estilo.startswith("Heading")):
        t = str(t).replace("H", "h")            # como en el PDF: la H mayúscula de la uncial parece una D
    p = (f'<w:pStyle w:val="{estilo}"/>' if estilo else "") + ppr
    return f"<w:p>{f'<w:pPr>{p}</w:pPr>' if p else ''}{_runs(t, extra)}</w:p>"


def _tabla(cab, filas, an, ancho):
    g = [round(ancho * w / sum(an)) for w in an]
    junta = len(filas) <= 7
    def fila(r, c, sigue=False):
        som = '<w:shd w:val="clear" w:color="auto" w:fill="DEDCD8"/>' if c else ""; cel = ""
        for x, w in zip(r, g):
            x = "☐" if isinstance(x, dict) else x; cel += f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{som}</w:tcPr>{_par(f"**{x}**" if c and x else x, "Celda", "<w:keepNext/>" if c or sigue else "")}</w:tc>'
        return f"<w:tr><w:trPr><w:cantSplit/>{'<w:tblHeader/>' if c else ''}</w:trPr>{cel}</w:tr>"
    return (f'<w:tbl><w:tblPr><w:tblStyle w:val="Rejilla"/><w:tblW w:w="{sum(g)}" w:type="dxa"/><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{w}"/>' for w in g) + "</w:tblGrid>"
            + (fila(cab, True) if cab else "") + "".join(fila(r, False, junta and k < len(filas) - 1) for k, r in enumerate(filas)) + "</w:tbl>" + '<w:p><w:pPr><w:spacing w:after="0" w:line="120" w:lineRule="exact"/></w:pPr></w:p>')


def _estilos(tam):
    m = int(tam * 2)
    def s(i, n, base, ppr, rpr, extra=""):
        return f'<w:style w:type="paragraph" {extra}w:styleId="{i}"><w:name w:val="{n}"/>{f"<w:basedOn w:val=%s{base}%s/>" % (chr(34), chr(34)) if base else ""}<w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>'
    u = '<w:rFonts w:ascii="Uncial Antiqua" w:hAnsi="Uncial Antiqua" w:cs="Uncial Antiqua"/>'; bor = "".join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="8C8A85"/>' for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
    caja = "".join(f'<w:{x} w:val="single" w:sz="10" w:space="5" w:color="171414"/>' for x in ("top", "left", "bottom", "right"))
    return (f'{CAB}<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="EB Garamond" w:hAnsi="EB Garamond" w:cs="EB Garamond" w:eastAsia="EB Garamond"/><w:sz w:val="{m}"/><w:szCs w:val="{m}"/><w:lang w:val="es-ES"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="110" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>' + s("Normal", "Normal", "", '<w:jc w:val="both"/>', "", 'w:default="1" ')
            + s("Title", "Title", "Normal", '<w:spacing w:before="1200" w:after="120"/><w:jc w:val="center"/>', u + '<w:sz w:val="68"/>') + s("Subtitle", "Subtitle", "Normal", '<w:jc w:val="center"/>', '<w:i/><w:sz w:val="26"/>')
            + s("Heading1", "heading 1", "Normal", '<w:keepNext/><w:spacing w:before="260" w:after="80"/><w:jc w:val="left"/><w:outlineLvl w:val="0"/>', u + '<w:sz w:val="40"/>') + s("Heading2", "heading 2", "Normal", '<w:keepNext/><w:spacing w:before="180" w:after="40"/><w:jc w:val="left"/><w:outlineLvl w:val="1"/>', u + '<w:sz w:val="28"/>')
            + s("Heading3", "heading 3", "Normal", '<w:keepNext/><w:spacing w:before="100" w:after="0"/><w:jc w:val="left"/><w:outlineLvl w:val="2"/>', u + '<w:sz w:val="23"/>') + s("ListBullet", "List Bullet", "Normal", '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="50"/>', "")
            + s("Casilla", "Casilla", "Normal", '<w:spacing w:after="60"/><w:ind w:left="320" w:hanging="320"/><w:jc w:val="left"/>', "", 'w:customStyle="1" ') + s("Caja", "Caja", "Normal", f'<w:pBdr>{caja}</w:pBdr><w:shd w:val="clear" w:color="auto" w:fill="E6E6E3"/><w:spacing w:before="120" w:after="160"/><w:ind w:left="140" w:right="140"/>', "<w:i/>", 'w:customStyle="1" ')
            + s("Celda", "Celda", "Normal", '<w:spacing w:before="20" w:after="20"/><w:jc w:val="left"/>', f'<w:sz w:val="{m - 3}"/>', 'w:customStyle="1" ')
            + '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'
            f'<w:style w:type="table" w:customStyle="1" w:styleId="Rejilla"><w:name w:val="Rejilla"/><w:basedOn w:val="TableNormal"/><w:tblPr><w:tblBorders>{bor}</w:tblBorders></w:tblPr></w:style></w:styles>')


def _fuentes():
    """Fuentes incrustadas, ofuscadas como pide el formato (los 32 primeros bytes, con la clave)."""
    datos, tabla, rels = {}, {}, ""
    for n, (k, cual, fam) in enumerate((("r", "Regular", "EB Garamond"), ("b", "Bold", "EB Garamond"), ("i", "Italic", "EB Garamond"), ("bi", "BoldItalic", "EB Garamond"), ("u", "Regular", "Uncial Antiqua"))):
        with open(os.path.join(_dir(), ARCHIVOS[k]), "rb") as g:
            b = bytearray(g.read())
        clave = str(uuid.uuid5(uuid.NAMESPACE_URL, "marca2foundry/" + ARCHIVOS[k])).upper(); x = bytes.fromhex(clave.replace("-", ""))[::-1]
        for i in range(32):
            b[i] ^= x[i % 16]
        datos[f"word/fonts/font{n + 1}.odttf"] = bytes(b); tabla.setdefault(fam, []).append(f'<w:embed{cual} r:id="rId{n + 1}" w:fontKey="{{{clave}}}"/>'); rels += f'<Relationship Id="rId{n + 1}" Type="{R}/font" Target="fonts/font{n + 1}.odttf"/>'
    xml = f"{CAB}<w:fonts {W}>" + "".join(f'<w:font w:name="{fam}"><w:charset w:val="00"/><w:family w:val="roman"/><w:pitch w:val="variable"/>{"".join(l)}</w:font>' for fam, l in tabla.items()) + "</w:fonts>"
    return datos, xml, f'{CAB}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>'


def _seccion(cols, tipo="continuous", dentro=True, margen=True):
    m = 'w:top="920" w:right="920" w:bottom="1240" w:left="920" w:header="400" w:footer="480"' if margen else 'w:top="0" w:right="0" w:bottom="0" w:left="0" w:header="0" w:footer="0"'
    x = f'<w:sectPr>{"<w:footerReference w:type=%sdefault%s r:id=%srId4%s/>" % ((chr(34),) * 4) if margen else ""}<w:type w:val="{tipo}"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar {m} w:gutter="0"/><w:cols w:space="{CALLE}"{f" w:num=%s{cols}%s" % (chr(34), chr(34)) if cols > 1 else ""}/></w:sectPr>'
    return f'<w:p><w:pPr><w:spacing w:after="0" w:line="20" w:lineRule="exact"/>{x}</w:pPr></w:p>' if dentro else x


def _foto():
    cx, cy = 7560310, 10692130
    return ('<w:p><w:pPr><w:spacing w:after="0"/></w:pPr><w:r><w:drawing><wp:anchor xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="1" behindDoc="1" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/>'
            f'<wp:positionH relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionH><wp:positionV relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionV><wp:extent cx="{cx}" cy="{cy}"/><wp:wrapNone/><wp:docPr id="1" name="Portada" descr="Portada"/>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="1" name="portada.jpg"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="rId5"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:anchor></w:drawing></w:r></w:p>')


def guia(f, c, carpeta=None):
    P = lp.de(f); bl = ld.guia(f, c); o = []; foto = None
    if P["portada"]:
        import pymupdf
        foto = pymupdf.open("pdf", ld.pdf_guia(f, c, carpeta, solo_portada=True))[0].get_pixmap(dpi=150).tobytes("jpeg"); o += [_foto(), _seccion(1, "nextPage", margen=False)]
    if P["d_indice"]:
        o += [_par(f["titulo"], "Title"), _par(P["liga"], "Subtitle"), _par(f"{c['codigo']}, versión {f['version']}", "Subtitle"), _par("Créditos", "Heading3")]; og = f["original"]
        for k, v in (("Aventura original", ", ".join(x for x in (og.get("titulo"), og.get("publicacion")) if x)), ("Autoría de la aventura", og.get("autores")), ("Adaptación a competición", f.get("adaptador"))):
            if v:
                o.append(_par(f"**{k}:** {ld._limpio(v)}", None, '<w:spacing w:after="0"/>'))
        o += [_par("*Documento de aficionados para el juego organizado. Cita páginas y no reproduce el texto de la aventura, que pertenece a sus autores.*", None, '<w:spacing w:before="160"/>'), _seccion(1, "nextPage")]
    modo = 2; ini = True                      # columnas de la sección en curso; una sección se cierra al cambiar de modo
    def a_modo(n):
        nonlocal modo, ini
        if n != modo:
            o.append(_seccion(modo, "nextPage" if ini and (P["d_indice"] or P["portada"]) else "continuous")); modo = n; ini = False
    ancha = lambda i: 0 <= i < len(bl) and bl[i][0] == "tabla" and bl[i][4]  # noqa: E731
    for i, b in enumerate(bl):
        k = b[0]
        lleno = k == "notas" or ancha(i) or (k == "h" and (ancha(i + 1) or bl[min(i + 1, len(bl) - 1)][0] == "p" and ancha(i + 2))) or (k == "p" and (ancha(i + 1) or ancha(i - 1)))
        a_modo(1 if lleno else 2)
        if k == "h":
            o.append(_par(b[2], f"Heading{b[1]}"))
        elif k == "p":
            o.append(_par(b[1]))
        elif k == "caja":
            o.append(_par(b[1], "Caja"))
        elif k == "ul":
            o += [_par(x, "ListBullet") for x in b[1]]
        elif k == "casillas":
            o += [_par("☐  " + x, "Casilla") for _, x in b[1]]
        elif k == "ficha":
            o += [_par(b[1], "Heading3"), _par(b[2])]
        elif k == "campo":
            o.append(_par(f"**{b[1]}:** ______________________", None, '<w:jc w:val="left"/>'))
        elif k == "tabla":
            o.append(_tabla(b[1], b[2], b[3], ANCHO if b[4] else COL))
        elif k == "notas":
            o += [_par(b[1], "Heading1"), _par("")]
    doc = f'{CAB}<w:document {W}><w:body>{"".join(o)}{_seccion(modo, "continuous", dentro=False)}</w:body></w:document>'
    num = f'{CAB}<w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:suff w:val="space"/><w:lvlText w:val="▪"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="260" w:hanging="220"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'
    un = '<w:rFonts w:ascii="Uncial Antiqua" w:hAnsi="Uncial Antiqua"/><w:sz w:val="22"/>'; cam = "".join(f"<w:r><w:rPr>{un}</w:rPr>{x}</w:r>" for x in ('<w:fldChar w:fldCharType="begin"/>', '<w:instrText xml:space="preserve"> PAGE </w:instrText>', '<w:fldChar w:fldCharType="separate"/>', "<w:t>1</w:t>", '<w:fldChar w:fldCharType="end"/>'))
    pie = ld.pie_de(f, c); pieX = f'{CAB}<w:ftr {W}><w:p><w:pPr><w:spacing w:after="0"/><w:jc w:val="center"/></w:pPr>{cam}</w:p>{_par(f"*{ld._limpio(pie)}*", None, "<w:spacing w:after=%s0%s/><w:jc w:val=%sright%s/>" % ((chr(34),) * 4), "<w:color w:val=%s615E5C%s/><w:sz w:val=%s15%s/>" % ((chr(34),) * 4))}</w:ftr>'
    datos, tab, relf = _fuentes(); ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    arch = {"[Content_Types].xml": f'{CAB}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="jpg" ContentType="image/jpeg"/><Default Extension="odttf" ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/>'
            f'<Override PartName="/word/document.xml" ContentType="{T}document.main+xml"/><Override PartName="/word/styles.xml" ContentType="{T}styles+xml"/><Override PartName="/word/numbering.xml" ContentType="{T}numbering+xml"/><Override PartName="/word/fontTable.xml" ContentType="{T}fontTable+xml"/><Override PartName="/word/settings.xml" ContentType="{T}settings+xml"/><Override PartName="/word/footer1.xml" ContentType="{T}footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
            "_rels/.rels": f'{CAB}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
            "word/_rels/document.xml.rels": f'{CAB}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/styles" Target="styles.xml"/><Relationship Id="rId2" Type="{R}/numbering" Target="numbering.xml"/><Relationship Id="rId3" Type="{R}/fontTable" Target="fontTable.xml"/><Relationship Id="rId4" Type="{R}/footer" Target="footer1.xml"/><Relationship Id="rId6" Type="{R}/settings" Target="settings.xml"/>' + (f'<Relationship Id="rId5" Type="{R}/image" Target="media/portada.jpg"/>' if foto else "") + "</Relationships>",
            "word/settings.xml": f'{CAB}<w:settings {W}><w:embedTrueTypeFonts/><w:autoHyphenation/><w:hyphenationZone w:val="425"/></w:settings>', "word/document.xml": doc, "word/styles.xml": _estilos(P["letra"]), "word/numbering.xml": num, "word/footer1.xml": pieX, "word/fontTable.xml": tab, "word/_rels/fontTable.xml.rels": relf, **datos, **({"word/media/portada.jpg": foto} if foto else {}),
            "docProps/core.xml": f'{CAB}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>{escape(pie)}</dc:title><dc:creator>marca2foundry</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">{ahora}</dcterms:created></cp:coreProperties>'}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, x in arch.items():
            z.writestr(n, x)
    return buf.getvalue()
