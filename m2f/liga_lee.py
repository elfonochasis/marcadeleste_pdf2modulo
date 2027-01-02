"""Lectura de la aventura para competición: qué apartados se juegan, quién es enemigo, qué dificultad tiene cada encuentro, cuánto se tarda y qué
objetivos plantea el texto. Todo son estimaciones para proponer un borrador mejor: nada de esto puntúa ni sustituye a la revisión."""
import re

from .fichas import norm

# ------------------------------------------------------------------ títulos
_CLAVE = re.compile(r"^\s*(?:(\d{1,3}\.[a-zñ])\s|(\d{1,3}(?:\.?[a-zñ])?)\s*[.\-–—:)]|(\d{1,3})\s+(?=[A-ZÁÉÍÓÚÑ¿¡«“]))")


_SITIO = re.compile(r"^(?:el |la |los |las |un |una |gran |antigu[oa] |viej[oa] )*(?:sal[ao]n?|salas|c[aá]mara|estancia|habitaci|biblioteca|cripta|tumba|templo|torre|cueva|caverna|gruta|laboratorio|santuario|altar|capilla|cocina|patio|puerta|puente|pozo|almac[eé]n|aposento|despacho|guarida|cubil|mazmorra|celda|s[oó]tano|bodega|"
                    r"pasillo|t[uú]nel|galer[ií]a|entrada|acceso|atalaya|castillo|fortaleza|fort[ií]n|campamento|casa|caba[ñn]a|posada|taberna|mina|lago|isla|claro|bosque|ruinas?|cementerio|mausoleo|pante[oó]n|plaza|fragua|herrer[ií]a|observatorio|c[uú]pula|foso|escalera|rampa|dormitorio|comedor|armer[ií]a|"
                    r"barrac|cuartel|torre[oó]n|muelle|bah[ií]a|nido|trono|sagrario|osario|catacumba|cisterna|alcantarilla|establo|granero|molino|zona|refugio|recinto|bastión|baluarte|cuerpo de guardia|jard[ií]n|terraza|desv[aá]n|vest[ií]bulo|recibidor)", re.I)


def es_lugar(t):
    return bool(_SITIO.match(t or ""))


def clave(t):
    """El número de sala con que empieza un título («7.a Tambores» → «7.a») o None."""
    m = _CLAVE.match(t or "")
    return next(g for g in m.groups() if g) if m else None


def limpio(t):
    """Un título listo para enseñar: sin número, viñeta, letra suelta, modificador ni signos colgando."""
    t = re.sub(r"\s+", " ", t or "").strip()
    t = re.sub(r"^\(\d+\)\s*(?=\w)", "", t)
    for _ in range(3):
        a = t
        t = re.sub(r"^[\-–—•»*·.:;,)\]<>|\s]+", "", t)
        t = re.sub(r"^\d{1,3}(?:\.?[a-zñ])?\s*[.\-–—:)]+\s*|^\d{1,3}\.[a-zñ]\s+|^\d{1,3}\s+(?=[A-ZÁÉÍÓÚÑ¿¡«“])|^[b-df-np-xz]\s*[.)]\s*|^[a-zñ]\s+(?=[A-ZÁÉÍÓÚÑ])", "", t)
        if t == a:
            break
    t = re.sub(r"\s*\((?:[+\-–]\s*\d+|\d+(?:\s*[-–]\s*\d+)?\s+en\s+\d*d\d+|ver [^)]*|anj|pnj)\)\s*$", "", t, flags=re.I)
    return re.sub(r"[\s:;,.\-–—(\[]+$", "", t)


FONDO = re.compile(r"^(?:[ií]ndice|contenido|introducci[oó]n|breve historia|el clima|localizaci[oó]n$|c[oó]mo (?:involucrar|empezar|enganchar)|involucrar|trasfondo|antecedentes|pr[oó]logo|sinopsis|resumen|requisitos|rumores|presentaci[oó]n|agradecimientos|sobre (?:la|el|los) |sobre$|acerca de|dedicatoria|cr[oó]nica|epilogo|ep[ií]logo|"
                   r"conclusi[oó]n|consecuencias|semillas|continuar[aá]?|m[aá]s aventuras|nota(?:s)? (?:para|del|sobre)|informaci[oó]n para|c[oó]mo (?:dirigir|usar|utilizar|jugar|se vive|empezar)|dirigir |gesti[oó]n de|tipos de escena|"
                   r"la historia (?:hasta|de|conocida|real)|la verdadera historia|historia$|geograf[ií]a|econom[ií]a|cultura|religi[oó]n|gobierno|clima|burocracia|turismo|algo de |gancho|opciones de enganche|enganches?|motivaci[oó]n|recompensas?|experiencia|"
                   r"puntos de experiencia|finaliz|terminando|fin de la aventura|desenlace alternativo|refranes|proverbios|vestir )|ganchos? (?:de|para)|enganche|para el narrador", re.I)
REGLAS = re.compile(r"^(?:tablas? (?:de|del|para)|habilidades especiales|tiradas? de|tirada$|nuev[oa]s? (?:monstruos?|clases?|conjuros?|objetos?|armas?|reglas?|criaturas?|razas?)|monstruos?$|criaturas?$|bestiario|conjuros?$|equipo$|armas?$|armas |armaduras?|"
                    r"objetos m[aá]gicos|reglas?|pifias|cr[ií]ticos|composici[oó]n del|c[aá]lculo de|dg totales|d[aá]o por|encuentros? aleatorios?|encuentros? errantes?|monstruos errantes|licencia|ogl|quinta edici|5\.?ª edici|conversi[oó]n a|\d+(?:\.\d+)?\s*/\s*ogl|mapas?$|ayudas? de juego|handouts?|referencias|"
                    r"clases? de|hoja de personaje|estad[ií]sticas)|open game|\bogl\b", re.I)
FICHAS = re.compile(r"ap[eé]ndice|anexo|dramatis|antagonistas|reparto|personajes (?:no jugadores|principales|importantes|de la aventura)|\b(?:pnj|anj)s?\b|\bfichas\b|otros aldeanos|gu[ií]as (?!del)|habitantes$|s[eé]quito", re.I)
PREGEN = re.compile(r"pregenerad|\bajs?\b.{0,20}(?:listos|ejemplo|prueba)|personajes (?:jugadores|de ejemplo|listos)|aventureros (?:de ejemplo|listos)", re.I)


def uso(titulo, capitulo, n_actores, con_clave, letras=0):
    """Para qué sirve un apartado: «juego» (se juega), «fondo» (lo lee el máster), «reglas», «fichas» o «pregen»."""
    t, c = limpio(titulo), limpio(capitulo)
    if PREGEN.search(t) or PREGEN.search(c):
        return "pregen"
    if REGLAS.search(t) or re.match(r"(?i)(?:acciones|reacciones|t[aá]cticas|tirada\b)", t):
        return "reglas"
    if FICHAS.search(t) or (FICHAS.search(c) and not con_clave) or (re.search(r"^(?:monstruos|criaturas|bestiario)", c, re.I) and not con_clave) or (n_actores >= 7 and not con_clave and letras < 1200 * n_actores):
        return "fichas"
    if FONDO.search(t) or (FONDO.search(c) and not con_clave and not n_actores and not re.match(r"(?i)[ií]ndice|cr[eé]ditos|contenido", c)):
        return "fondo"
    return "juego"


# ------------------------------------------------------------------ dificultad
NIVELES_FUERZA = [(0.25, "facil", "Fácil"), (0.75, "normal", "Normal"), (1.5, "dura", "Dura"), (3.0, "muy_dura", "Muy dura"), (9e9, "desmedida", "Desmedida")]


def fuerza(lista, nivel, heroes=5):
    """Fuerza de un grupo de enemigos [(cuántos, dg, peligroso)] frente al grupo de diseño. 1 = más o menos a la par. → {x, clave, nombre}"""
    x = sum(n * max(0.5, dg or 0.5) ** 2 * (1.35 if pel else 1) for n, dg, pel in lista) / max(1, heroes * nivel * nivel)
    if any(dg and dg > nivel + 2 for _, dg, _ in lista):
        x = max(x, 0.76)
    k, nom = next((k, nom) for tope, k, nom in NIVELES_FUERZA if x < tope)
    return {"x": round(x, 2), "clave": k, "nombre": nom}


# ------------------------------------------------------------------ tiempo de juego
def minutos(s, fz=None):
    """Lo que se tarda en jugar un apartado: leerlo y explorarlo, y el combate si lo hay."""
    if s.get("uso", "juego") != "juego":
        return 0
    letras = sum(len(t) for _, t in s["textos"])
    return round(min(22, 1 + letras / 260) + (10 + 12 * min(1.6, fz["x"]) if fz else 0))


def horas(m):
    h = round(m / 30) / 2
    return "media hora" if h <= 0.5 else f"{h:g}".replace(".", ",") + (" hora" if h == 1 else " horas")


def capitulos(secs, tope):
    """Reparte los apartados que se juegan en tandas seguidas de unos `tope` minutos, cortando mejor donde cambia el capítulo. → [[id…]…]"""
    j = [s for s in secs if s["min"]]; total = sum(s["min"] for s in j)
    n = max(1, int(-(-total // max(30, tope))))
    if n == 1 or len(j) < 2 * n:
        return [[s["id"] for s in j]]
    ac = [0]
    for s in j:
        ac.append(ac[-1] + s["min"])
    # programación dinámica: coste de cada tanda = lo que se aparta de la media, con premio por cortar al cambiar de capítulo
    media = total / n; INF = 1e18
    def coste(a, b):
        return (ac[b] - ac[a] - media) ** 2 / media + (0 if b == len(j) or j[b]["cap"] != j[b - 1]["cap"] else media * 0.12)
    mejor = [[INF] * (len(j) + 1) for _ in range(n + 1)]; de = [[0] * (len(j) + 1) for _ in range(n + 1)]; mejor[0][0] = 0
    for k in range(1, n + 1):
        for b in range(1, len(j) + 1):
            for a in range(b - 1, k - 2, -1):
                if ac[b] - ac[a] > media * 2.2 and a < b - 1:
                    break
                if mejor[k - 1][a] < INF:
                    v = mejor[k - 1][a] + coste(a, b)
                    if v < mejor[k][b]:
                        mejor[k][b] = v; de[k][b] = a
    out, b = [], len(j)
    for k in range(n, 0, -1):
        a = de[k][b]; out.append([s["id"] for s in j[a:b]]); b = a
    return out[::-1]


# ------------------------------------------------------------------ amigos y enemigos
_LUCHA = r"(?:atac|ataqu|combat|luch|derrot|hostil|embosc|enemig|venc|mata|acabar con|destru|amenaz|villan|malvad|esbirr|secuestr|tirano|cruel)"
_AMIGO = r"(?:alia[dr]|ayud|contrat|encarg|agradec|recompens|acompañ|amig|pide|ruega|ofrece|tabern|posader|alcald|sacerdot)"
_CARGO = re.compile(r"\b(?:jefe|caudillo|rey|reina|se[ñn]or|lider|nigromante|bruj[oa]|gran|matriarca|capitan|chaman|sumo|archi\w+|lord|principe|princesa|dragon|vampiro|demonio|liche|hechicer[oa]|general|avatar|guardian)\b")


def nombre_corto(n):
    return re.sub(r"\s*[(,].*$", "", n or "").strip()


def menciones(nombre, textos_norm):
    """Cuántas veces se nombra a alguien (por su nombre corto entero o, si es propio, por su primera palabra)."""
    n = norm(nombre_corto(nombre)); p = n.split(" ")[0]
    if not n:
        return 0
    c = len(re.findall(rf"\b{re.escape(n)}", textos_norm))
    return max(c, len(re.findall(rf"\b{re.escape(p)}\b", textos_norm)) if len(p) > 4 and p not in GENERICOS else 0)


GENERICOS = {"guerrero", "soldado", "guardia", "caballero", "elfo", "enano", "orco", "trasgo", "humano", "bandido", "mercenario", "campesino", "aldeano", "sacerdote", "clerigo", "mago", "ladron", "gran", "señor", "senor", "capitan", "viejo", "joven", "serpiente", "araña", "arana"}


def hostil(c, texto_norm):
    """¿Es un enemigo? Las criaturas, salvo prueba en contra; los PNJ, si el texto o su alineamiento lo dicen."""
    al = norm(c.get("alineamiento") or ""); v = 0 if c.get("pnj") else 2
    v += 2 if "caot" in al or "malv" in al else -2 if "legal" in al or "bueno" in al else 0
    p = norm(nombre_corto(c["nombre"])).split(" ")[0]; trato = False
    if len(p) > 3:
        for m in list(re.finditer(rf"\b{re.escape(p)}", texto_norm))[:40]:
            z = texto_norm[max(0, m.start() - 70):m.end() + 70]
            amigo = bool(re.search(_AMIGO, z)); trato = trato or amigo; v += (0.5 if re.search(_LUCHA, z) else 0) - (0.4 if amigo else 0)
    return v > 0.4 or (v >= 0 and not trato and bool(c.get("px")))      # con ficha de combate y sin trato amistoso: puede ser un enemigo


def con_cargo(n):
    return bool(_CARGO.search(norm(n)))


_FEM = {"araña", "serpiente", "medusa", "bestia", "sierpe", "gorgona", "arpia", "bruja", "momia", "hidra", "quimera", "mantícora", "manticora", "gargola", "rata", "loba", "reina", "sombra", "aparicion", "lamia", "nereida", "sirena", "esfinge", "doncella", "guardia", "lechuza", "abominacion", "criatura", "planta", "larva"}


def _genero(p):
    q = norm(p)
    return "f" if q in {norm(x) for x in _FEM} or (q.endswith("a") and q not in ("centinela", "chama", "guardia", "poltergeista", "espectra", "fantasma", "profeta", "pirata", "demonista", "mapa", "enigma", "problema")) or re.search(r"(?:cion|sion|dad|tud|triz)$", q) else "m"


def es_plural(n):
    p = norm(nombre_corto(n)).split(" ")[0]
    return len(p) > 4 and p.endswith("s") and not p.endswith(("is", "us")) or bool(re.match(r"(?:los|las)\b", norm(n)))


def plural(p):
    return p if p.endswith("s") else p + ("s" if norm(p)[-1:] in "aeo" else "es")


def es_propio(nombre, secs):
    """¿Es el nombre de alguien? Lo es si en mitad de una frase se escribe siempre con mayúscula («…a Dörn…» frente a «…un ogro…»)."""
    p = re.escape(nombre_corto(limpio(nombre)).split(" ")[0]); t = " ".join(x for s in secs for _, x in s["textos"])
    may = len(re.findall(rf"(?<=[a-záéíóúñ,] ){p}\b", t)); mnu = len(re.findall(rf"\b{p.lower()}\b", t))
    return may >= 2 and may > 3 * mnu


def sujeto(c, n=1, propio=False):
    """«Ugruk Grat», «El centauro guerrero» o «Los mercenarios»: el nombre de un enemigo como sujeto de una frase. → (texto, plural)"""
    corto = re.sub(r"(?i)\s+de nivel\s+\d+.*$", "", limpio(nombre_corto(c["nombre"]))); pal = corto.split(" ")
    if re.match(r"(?i)(?:el|la|los|las)\s", corto):
        return corto[0].upper() + corto[1:], corto.lower().startswith(("los ", "las "))
    gen = norm(pal[0]) in GENERICOS or not c.get("pnj")
    propio = (propio and not es_plural(corto)) or not gen or (len(pal) > 1 and all(x[:1].isupper() or x.lower() in ("de", "del", "la", "el", "los", "y") for x in pal) and c.get("pnj"))
    if propio:
        return corto, False
    f = _genero(pal[1] if norm(pal[0]) == "gran" and len(pal) > 1 else pal[0].rstrip("s") if es_plural(corto) else pal[0]) == "f"; b = corto[0].lower() + corto[1:]
    if es_plural(corto) or n > 1:
        b = b if es_plural(corto) else " ".join(plural(x) if i == 0 else (plural(x.lower()) if i == 1 and norm(x) not in ("de", "del") and len(x) > 3 else x) for i, x in enumerate(b.split(" ")))
        return ("Las " if f else "Los ") + b, True
    return ("La " if f else "El ") + b, False


# ------------------------------------------------------------------ objetivos que plantea el texto
_PARA = {"que", "para", "y", "e", "o", "u", "antes", "si", "cuando", "mientras", "porque", "pero", "con", "sin", "mediante", "durante", "desde", "hasta", "por", "en", "sera", "es", "son", "ha", "han", "debe", "deben", "puede", "pueden", "no", "lo", "se", "como",
         "a", "al", "donde", "cuyo", "cuya", "esta", "estan", "fue", "era", "tras", "contra", "entre", "sobre", "ante", "le", "les", "ni", "ya", "tendra", "tendran", "sino", "bajo", "segun", "asi", "luego", "aunque", "mas", "solo", "todavia", "aun", "hay", "tiene", "tienen", "seria", "podria", "podra", "podran"}
_COSAS_NO = re.compile(r"\b(?:tirad|salvaci|da[ñn]o|trampa|puntos?|pg\b|px\b|conjuro|nivel|turno|asalto|modificador|bonific|penaliz|caracter[ií]stic|aliento|tiempo|camino|pista|rastro|informaci|secret|combate|equilibrio|hemorragia|ser\b|efecto|sorpresa|ataque|golpe|ca[ií]da|"
                       r"puerta|cerradura|algo|nada|resto|otra|otro|siguiente|misma|mismo|manera|forma|sal[ae]\b|zona|contenido|lugar|dinero|pasadizo|personajes|aventurer|h[eé]roe|jugador|grupo|partida|r[ií]o\b|edificio|estad[ií]stic|resultado|listado|fortuna|apoyo|control|soluci|libros|correct|cosas?\b|palacio|cueva|colmena|estancia|enemig|amenaza|asaltante|intruso|guardias|inmediato|gesta\b|ataduras|cadenas|nervios|"
                       r"intereses|acuerdo|paz\b|tesoro\b|fuente\b|tapia|d[ií]a\b|pr[oó]xim|m[aá]ximo|ayuda|problema|desafio|peligro|a[ñn]os|vida\b|aventura|situaci|sesi[oó]n|partida|jugador|master|narrador|sistema|valor|total|posici)", re.I)
_OBJ = r"((?:a |al )?(?:[A-ZÁÉÍÓÚÑ][\wáéíóúñü]+|el|la|los|las|su|sus|un|una|dich[oa]s?|est[ae]s?|al|del)\b[^.;:,()«»\"!?\n]{0,90})"
_VERBOS = [   # tipo, infinitivos, plantilla según el objeto ({X} con mayúscula inicial, {x} dentro de la frase)
    ("rescate", r"rescatar|liberar|salvar|poner a salvo", "{X} {está} a salvo"),
    ("objeto", r"recuperar|conseguir|obtener|hacerse con|localizar|encontrar|hallar", "El grupo tiene {x} en su poder"),
    ("destruir", r"destruir|purificar", "{X} {ha} dejado de existir"),
    ("amenaza", r"acabar con|derrotar|eliminar|vencer|matar|poner fin a|librarse de|expulsar", "{X} {deja} de ser una amenaza"),
    ("impedir", r"impedir|detener|frustrar", "Se ha impedido {x}"),
    ("proteger", r"proteger|defender|escoltar", "{X} {sigue} a salvo"),
    ("cerrar", r"sellar|clausurar", "{X} {ha} quedado fuera de servicio, sin que nadie pueda usar{lo}"),
]
_PERSONA = re.compile(r"\b(?:hij[oa]s?|ni[ñn][oa]s?|muchach[oa]s?|princesa|pr[ií]ncipe|alcalde|espos[oa]|herman[oa]s?|padre|madre|prisioner[oa]s?|cautiv[oa]s?|reh[eé]n|rehenes|aldean[oa]s?|mercader(?:es)?|familia|doncella|noble|sacerdote|ermita[ñn]o|desaparecid[oa]s?|joven|j[oó]venes|vecin[oa]s?|se[ñn]or|se[ñn]ora|compa[ñn]er[oa]s?|criatura|unicornio|potrillo|viajer[oa]s?|soldados?|gente|pueblo|aldea|villa|ciudad)\b", re.I)

_NO_ES_META = re.compile(r"\b(?:trampillas?|(?:el|del) mal$|legendari[oa]$|riendas|poder|poco|favor|minas?|fortaleza|castillo|palacio|guarida|(?:la|una|su) casa$|hogar|dosis|valor|atencion|datos|madera|cuero|telas?|metal|hierro|piedras?|ropas?|agua|comida|viveres|armas?|armaduras?|materiales?|componentes|ingredientes|empleo|trabajo|refugio|cobijo|descanso|suelo|aire|articulos?|nombres?|mapas?$|huellas?|restos|cuerpos?|cadaver\w*|manchas?|marcas?|objetos?|articulos?|numeros?|detalles?|referencias?|motivos?|respuestas?|salida|entrada|permiso|beneficios?|bonus|sentido|equipo)\b")
_DE_REGLAS = re.compile(r"(?i)\b(?:capacidad(?:es)? (?:de|para)|capa(?:z|ces) de|recomendamos|aconsejamos|podemos (?:leer|encontrar)|escenario de campa[ñn]a|gazetteer|caja (?:azul|roja|verde)|manual (?:b[aá]sico|de)|se alimenta|este conjuro|reglamento|reglas|en la p[aá]gina|estad[ií]sticas|el (?:m[aá]ster|narrador|dj) (?:puede|debe|podr))\b")
_LUGAR = re.compile(r"\b(?:pueblo|aldea|villa|ciudad|barrio|gentes?|aldean[oa]s|poblado|comarca|reino|familia|bosque)\b", re.I)


def _objeto(t):
    """Recorta el complemento: «a la hija del alcalde que fue raptada» → («la hija del alcalde», plural, género)."""
    t = re.sub(r"^\s*(?:a\s+(?=el|la|los|las|su|un|[A-ZÁÉÍÓÚÑ]))", "", t.strip()); t = re.sub(r"^al\s+", "el ", t); t = re.sub(r"^del\s+", "el ", t)
    pal = []
    for w in t.split():
        q = norm(w)
        if pal and re.match(r"[+\-]?\d", w):
            break
        if pal and (q in _PARA or (len(pal) > 1 and re.search(r"(?:ando|iendo|aron|ieron|aban|ian|[aei]ran?)$", q) and len(q) > 5)):
            break
        pal.append(w)
        if len(pal) >= 9:
            break
    while pal and norm(pal[-1]) in ("de", "del", "la", "el", "los", "las", "un", "una", "su", "sus", "muy", "tan", "otro", "cada", "este", "esta"):
        pal.pop()
    if not pal or (len(pal) < 2 and not pal[0][:1].isupper()):
        return None
    x = " ".join(pal); a = norm(pal[0]); nuc = norm(pal[1]) if len(pal) > 1 and a in ("el", "la", "los", "las", "un", "una", "su", "sus", "este", "esta", "dicho", "dicha") else a
    pl = a in ("los", "las", "sus", "estos", "estas") or (a in ("dichos", "dichas"))
    return x, pl, "f" if a in ("la", "las", "una", "esta") or (a in ("su", "sus") and _genero(nuc) == "f") else "m"


def _frase(plantilla, x, pl, gen):
    x = re.sub(r"^(?:est[eao]s?|dich[oa]s?)\s", {("m", False): "el ", ("f", False): "la ", ("m", True): "los ", ("f", True): "las "}[(gen, pl)], x, flags=re.I)
    d = {"X": x[0].upper() + x[1:], "x": x if x[:1].isupper() and not re.match(r"(?:El|La|Los|Las|Un|Una|Su|Sus)\s", x) else x[0].lower() + x[1:], "está": "están" if pl else "está", "ha": "han" if pl else "ha", "deja": "dejan" if pl else "deja", "sigue": "siguen" if pl else "sigue",
         "lo": ("las" if gen == "f" else "los") if pl else ("la" if gen == "f" else "lo")}
    return plantilla.format(**d)


def metas(secs, maximo=8, titulo=""):
    """Objetivos que el texto plantea a los héroes, escritos como estados del mundo. → [{tipo, enunciado, frase, pag, peso}], de más a menos claro."""
    hall = {}; tit = {w for w in norm(titulo).split(" ") if len(w) > 4}; todo = norm(" ".join(t for s in secs for _, t in s["textos"]))
    for s in secs:
        if s.get("uso") in ("reglas", "fichas", "pregen") or s.get("apendice"):
            continue
        gancho = bool(re.search(r"gancho|enganche|introducci|encargo|misi[oó]n|comienzo|inicio|llamada|audiencia|conclusi|trasfondo|sinopsis|resumen|consecuencias|finaliz", s["titulo"] + " " + s["capitulo"], re.I))
        for pag, t in s["textos"]:
            for tipo, vb, pl_ in _VERBOS:
                for m in re.finditer(rf"\b(?:{vb})\s+{_OBJ}", t):
                    o = _objeto(m.group(1))
                    if not o or _COSAS_NO.search(o[0]) or len(o[0]) < 5:
                        continue
                    if tipo == "rescate" and not (_PERSONA.search(o[0]) or re.match(r"[A-ZÁÉÍÓÚÑ]", o[0])):
                        continue
                    if re.search(r"\b(?:no|sin|imposible|nadie)\s(?:\S+\s){0,3}$", t[max(0, m.start() - 40):m.start()], re.I) or (tipo == "impedir" and not re.search(r"(?i)^(?:el|la|los|las|un|una|su)\s", o[0])):
                        continue
                    cab = next((w for w in norm(o[0]).split(" ") if len(w) > 3 and w not in ("esta", "este", "estos", "dicho")), "")
                    if tipo in ("objeto", "destruir") and (_NO_ES_META.search(norm(o[0])) or _SITIO.match(norm(o[0]))):
                        continue
                    tp, plant = tipo, pl_
                    if tipo in ("destruir", "amenaza") and _LUGAR.search(o[0]):       # «una trama para destruir la ciudad»: lo que importa es que siga en pie
                        tp, plant = "proteger", "{X} {sigue} a salvo"
                    if tipo == "objeto" and _PERSONA.search(o[0]):
                        tp, plant = "rescate", "{X} {está} a salvo"
                    ini = max(t.rfind(". ", 0, m.start()) + 1, 0); fin = t.find(".", m.end()); fr = t[ini:fin + 1 if fin > 0 else len(t)].strip()
                    v = 1 + (1.5 if gancho else 0) + (1 if re.search(r"h[eé]roes|aventurer|personajes|\bgrupo|\bPJ|misi[oó]n|encarg|recompensa|deb(?:e|en|er[aá]n?)\b|objetivo|contrat|ruega|pide", fr) else 0) - ((1.6 if tipo == "objeto" else 0.8) if re.match(r"(?i)una?\s", o[0]) else 0) - (0.8 if re.match(r"(?i)sus?\s", o[0]) else 0) - (0.5 if tipo in ("objeto", "impedir") and not gancho else 0)
                    v += (1.2 if tit & set(norm(o[0]).split(" ")) else 0) + (0.4 if cab and todo.count(cab) >= 4 else -0.7 if cab and todo.count(cab) < 2 else 0)
                    if _DE_REGLAS.search(fr) or (tipo == "objeto" and re.search(r"(?i)\b(?:rebusc|registr|busc|examin|inspeccion)\w*", fr) and not gancho):      # lo que una criatura sabe hacer, o lo que aparece al rebuscar
                        v -= 2
                    if re.search(r"\bsi (?:los|el|alg)|tirada|\d+d\d+|podr[ií]an?|\bPG\b", fr):
                        v -= 0.8
                    k = (tp, " ".join(norm(o[0]).split(" ")[1:3]) or norm(o[0]))
                    a = hall.get(k)
                    if a:
                        a["peso"] += v * 0.6
                        if v > a["_v"] and len(o[0]) <= len(a["_o"]) + 25:
                            a.update(enunciado=_frase(plant, *o), frase=fr[:260], pag=pag, _v=v, _o=o[0])
                    else:
                        hall[k] = {"tipo": tp, "enunciado": _frase(plant, *o), "frase": fr[:260], "pag": pag, "peso": v, "_v": v, "_o": o[0], "_k": k[1]}
    out, vistos = [], set()
    for a in sorted(hall.values(), key=lambda a: -a["peso"]):
        if a["peso"] < 1 or a["_k"] in vistos:
            continue
        vistos.add(a["_k"]); out.append({k: (round(v, 1) if k == "peso" else v) for k, v in a.items() if not k.startswith("_")})
    return out[:maximo]
