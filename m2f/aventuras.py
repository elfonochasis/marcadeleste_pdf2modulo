"""Qué páginas de un PDF son la aventura: un rango que elige el usuario («12-40, 45») o, si el PDF trae varias, el tramo de cada una.

Una aventura se reconoce por cómo empieza: su «Introducción», «Trasfondo» o «Sinopsis» como título, o la frase «una aventura para 4-6
personajes de nivel 1-3». Si eso aparece en dos o más sitios del PDF, bien separados, hay varias aventuras; cada una empieza en la portada
o el título grande que tenga justo antes y acaba donde empieza la siguiente. Solo se mira la capa de texto: un PDF escaneado no se parte."""
import re
import unicodedata

INICIO = re.compile(r"(?i)^\W*(?:\d+[.\-)]?\s*)?(?:introducci[oó]n(?: para el (?:narrador|m[aá]ster|director de juego))?|trasfondo(?: de la aventura)?|sinopsis|antecedentes|resumen de la aventura|"
                    r"informaci[oó]n para el (?:narrador|m[aá]ster|director de juego)|notas para el (?:narrador|m[aá]ster)|pr[oó]logo|preludio)\W*$")
NIVEL = re.compile(r"(?i)\b(?:aventura|m[oó]dulo|escenario)\b[^.]{0,80}\bpara\b[^.]{0,60}\b(?:personajes|aventureros|jugadores|pjs?)\b|"
                   r"\bpara (?:un grupo de )?(?:\d+|dos|tres|cuatro|cinco|seis)(?:\s*(?:-|a|o)\s*(?:\d+|seis|ocho))?\s*(?:personajes|aventureros|jugadores|pjs?)\b[^.]{0,40}\bnivel")
FIN = re.compile(r"(?i)open game licen[sc]e|product identity|designation of open game content")


def paginas_de(texto, total):
    """«3-10, 14, 20-» → [3, …, 10, 14, 20, …, total]. Vacío o None = todas. Lo que no sea un rango válido lanza ValueError."""
    if texto is None or not str(texto).strip():
        return list(range(1, total + 1))
    if isinstance(texto, (list, tuple, set)):
        out = {int(n) for n in texto}
    else:
        out = set()
        for trozo in re.split(r"[,;\s]+", str(texto).strip()):
            m = re.fullmatch(r"(\d*)\s*(?:[-–—:]|\.\.)\s*(\d*)|(\d+)", trozo)
            if not m or trozo in "-–—:":
                raise ValueError(f"«{trozo}» no es una página ni un rango (ejemplo: 3-10, 14)")
            a, b = (int(m.group(3)),) * 2 if m.group(3) else (int(m.group(1) or 1), int(m.group(2) or total))
            if a > b:
                a, b = b, a
            out.update(range(a, b + 1))
    out = sorted(n for n in out if 1 <= n <= total)
    if not out:
        raise ValueError(f"ninguna de esas páginas está en el PDF (tiene {total})")
    return out


def rango(paginas):
    """[3, 4, 5, 9] → «3-5, 9»."""
    out, i = [], 0
    paginas = sorted(set(paginas))
    while i < len(paginas):
        j = i
        while j + 1 < len(paginas) and paginas[j + 1] == paginas[j] + 1:
            j += 1
        out.append(str(paginas[i]) if i == j else f"{paginas[i]}-{paginas[j]}"); i = j + 1
    return ", ".join(out)


def _pagina(page):
    """Lo que hace falta saber de una página: sus renglones (texto, tamaño, negrita), cuánto texto tiene y cuánto la cubren las imágenes."""
    import pymupdf
    renglones = []
    for b in page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_LIGATURES)["blocks"]:
        for l in b.get("lines", []):
            sp = [s for s in l["spans"] if s["text"].strip()]
            if sp:
                t = unicodedata.normalize("NFC", " ".join(" ".join(s["text"] for s in sp).split()))
                renglones.append((t, max(s["size"] for s in sp), all(s["flags"] & 16 or "bold" in s["font"].lower() for s in sp)))
    area = page.rect.width * page.rect.height
    try:
        cubre = max(((pymupdf.Rect(i["bbox"]) & page.rect).get_area() / area for i in page.get_image_info()), default=0)
    except Exception:  # noqa: BLE001
        cubre = 0
    return {"r": renglones, "letras": sum(len(t) for t, _, _ in renglones), "cubre": cubre}


def _titulo(pags, desde, cuerpo):
    """El texto más grande de la portada o de las dos páginas siguientes."""
    mejor = (0, "")
    for p in pags[desde:desde + 3]:
        grandes = [(s, t) for t, s, _ in p["r"] if s >= 1.3 * cuerpo and len(re.findall(r"[^\W\d_]", t)) >= 3 and not INICIO.match(t)]
        if grandes:
            tope = max(s for s, _ in grandes)
            t = " ".join(t for s, t in grandes if s >= 0.85 * tope)[:90].strip(" .:-–—")
            if tope > mejor[0] * 1.05 and t:
                mejor = (tope, t)
        if mejor[1] and p is pags[desde]:
            break
    t = mejor[1]
    return (t.capitalize() if t.isupper() else t) or ""


def primera(pdf):
    """La primera página (desde 1) con algo: en un PDF recortado, las de delante están en blanco."""
    return next((i + 1 for i, p in enumerate(pdf) if p.get_contents()), 1)


MARCA = "marca2foundry"      # en los metadatos del PDF recortado: «marca2foundry: páginas 12-40»


def recortar(ruta_pdf, paginas, destino, titulo=""):
    """Copia del PDF con solo esas páginas. Las demás se dejan en blanco y no se quitan (salvo las del final), para que cada una conserve su número:
    así «pág. 34» es la 34 del manual en el diario, en el editor y en los avisos."""
    import pymupdf
    elegidas = set(paginas)
    with pymupdf.open(ruta_pdf) as d:
        d.set_toc([])
        ultima = max(elegidas)
        if ultima < len(d):
            d.delete_pages(from_page=ultima, to_page=len(d) - 1)
        for i in range(len(d)):
            if i + 1 not in elegidas:
                r = d[i].rect; d.delete_page(i); d.new_page(-1 if i == len(d) else i, width=r.width, height=r.height)
        d.set_metadata({"title": titulo, "keywords": f"{MARCA}: páginas {rango(elegidas)}"})
        d.save(destino, garbage=3, deflate=True)
    return destino


def titulo_elegido(pdf):
    """El título que se puso al elegir las páginas; «» si el PDF no es un recorte nuestro o no se puso."""
    m = pdf.metadata or {}
    return (m.get("title") or "").strip() if (m.get("keywords") or "").startswith(MARCA) else ""


def mirar(ruta_pdf):
    """→ (número de páginas, aventuras que trae si son varias)"""
    import pymupdf
    with pymupdf.open(ruta_pdf) as d:
        n = len(d); marca = (d.metadata or {}).get("keywords") or ""
    try:
        return n, [] if marca.startswith(MARCA) else detectar(ruta_pdf)
    except Exception:  # noqa: BLE001  (un PDF raro se convierte entero, como siempre)
        return n, []


def detectar(ruta_pdf, minimo=4):
    """Las aventuras del PDF: [{"titulo", "desde", "hasta"}] (páginas desde 1). Una lista de menos de dos = no se han visto varias."""
    import collections
    import pymupdf
    with pymupdf.open(ruta_pdf) as d:
        pags = [_pagina(p) for p in d]
        indice = {p: t.strip() for _, t, p in reversed(d.get_toc()) if len(t.strip()) > 3}      # los marcadores del PDF, si tiene
    n = len(pags)
    if n < 2 * minimo:
        return []
    tam = collections.Counter()
    for p in pags:
        for t, s, _ in p["r"]:
            tam[round(s * 2) / 2] += len(t)
    if not tam:
        return []
    cuerpo = tam.most_common(1)[0][0]
    def arranca(i):      # ¿empieza aquí una aventura? Un título «Introducción»… o la frase de para quién es
        p = pags[i]; texto = " ".join(t for t, _, _ in p["r"])
        return any(INICIO.match(t) and (s >= 1.12 * cuerpo or negrita or t.isupper()) and len(t) < 60 for t, s, negrita in p["r"]) or bool(NIVEL.search(texto))
    def portada(i):      # poco texto y letra grande, o una imagen a toda página
        p = pags[i]
        return p["letras"] < 450 and (p["cubre"] > 0.6 or any(s >= 1.8 * cuerpo for _, s, _ in p["r"]))
    anclas = [i for i in range(n) if arranca(i)]
    grupos = []
    for i in anclas:      # «Introducción» y «Trasfondo» seguidos son el mismo comienzo
        if grupos and i - grupos[-1][-1] <= 5:
            grupos[-1].append(i)
        else:
            grupos.append([i])
    inicios = []
    for g in grupos:
        i = g[0]
        for k in range(i, max(i - 4, -1), -1):      # la portada de antes (con sus créditos por medio), si la tiene
            if portada(k):
                i = k
                while i > 0 and portada(i - 1) and i - 1 > (inicios[-1] if inicios else -1):
                    i -= 1
                i = max([j for j in range(i, k + 1) if pags[j]["cubre"] > 0.6], default=i)      # dos láminas seguidas: la primera es la contraportada de la anterior
                break
        if not inicios or i - inicios[-1] >= minimo:
            inicios.append(i)
    if len(inicios) < 2:
        return []
    inicios[0] = 0 if inicios[0] <= 3 else inicios[0]      # la portada y el índice del libro van con la primera
    def corto(k):      # una contraportada, un anuncio o un apéndice breve no son otra aventura
        fin = inicios[k + 1] if k + 1 < len(inicios) else n
        return fin - inicios[k] < minimo or sum(p["letras"] for p in pags[inicios[k]:fin]) < 5000
    k = len(inicios) - 1
    while k > 0:
        if corto(k):
            del inicios[k]
        k -= 1
    if len(inicios) < 2:
        return []
    out = []
    for k, i in enumerate(inicios):
        fin = (inicios[k + 1] if k + 1 < len(inicios) else n) - 1
        out.append({"titulo": (_titulo(pags, i, cuerpo) or next((indice[p] for p in (i + 1, i + 2, i + 3) if p in indice), ""))[:90] or f"Aventura {k + 1}", "desde": i + 1, "hasta": fin + 1})
    return out
