#!/usr/bin/env python3
"""Mapeo heurístico de códigos CAT (CODIGOS CAT.xlsx) contra los conceptos del Manual de Imágenes (OCL).

Para cada código CAT busca el concepto del manual más parecido dentro de la misma familia de modalidad,
comparando región/estructura, lateralidad y contraste, y lo clasifica:

  Cubierto              misma modalidad, región y lateralidad (y contraste si el CAT lo indica)
  Parcial               misma modalidad y región, pero difiere lateralidad / contraste / detalle
  Revisar               hay un candidato con similitud media: requiere revisión humana
  No cubierto           no hay concepto del manual con la misma modalidad y región
  Administrativo        no es un procedimiento de imagen (digitalización, complementos, etc.)

Uso:
    python3 scripts/mapeo_cat.py --cat "CODIGOS CAT.xlsx" --manual OCL_manual_imagenes_fonasa.xlsx \
        --out Mapeo_CAT_vs_Manual.xlsx

Requiere: openpyxl, rapidfuzz.
"""
import argparse
import collections
import re
import unicodedata

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from rapidfuzz import fuzz

# ------------------------------------------------------------------ normalización


def sin_tildes(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


# reemplazos de frases (se aplican antes de tokenizar, en orden)
FRASES = [
    (r"\(a\)", " anestesia "),
    (r"\bdra?\.?\s+[a-z]+", " "),                                 # "Dr. Hirsch", "Dra. Jiménez"
    (r"(?<=[a-z])\.(?=[a-z])", " "),                                # art.extrem.inf -> art extrem inf
    (r"\beco\s*\.?\s*doppler\b", " eco doppler "), (r"\beco\s*\.?\s*elastografia\b", " eco elastografia "),
    (r"\b(rm|resonancia)\s+(de\s+)?angio\b", " angiorm "), (r"\b(tc|tac)\s+(de\s+)?angio\b", " angiotc "),
    (r"\bcolangio\s*resonancia\b", " colangiorm abdomen "),
    (r"\bcoronariografia\b", " angiotc arteria coronaria "),
    (r"\bscore\s+(de\s+)?ca(lcio)?\s+coronario\b", " corazon calcio "),
    (r"\bartic\w*\s+acromio\s*clav\w*", " articulacion acromioclavicular "),
    (r"\bacromio\s*clav\w*", " acromioclavicular "),
    (r"\btemporo\s*mandibular\w*", " temporomandibular "),
    (r"\batlas\s+axis\b", " columna cervical odontoides "),
    (r"\bcavum(\s+rinofaring\w*)?\b", " nasofaringe "),
    (r"\bradio\s+y\s+(ulna|cubito)\b", " antebrazo "), (r"\btibia\s+y\s+perone\b", " pierna "),
    (r"\buretrocistografia\b", " vejiga uretra "), (r"\bcistografia\b", " vejiga "),
    (r"\benema\s+(de\s+)?colon\b", " colon "), (r"\btransito\s+intestinal\b", " intestino delgado "),
    (r"\bestudio\s+de\s+deglucion\b", " deglucion esofago "),
    (r"\bc/c\b", " con contraste "), (r"\bs/c\b", " sin contraste "),
    (r"\bart\.?\s*temp\.?\s*mand\.?", " temporomandibular "),
    (r"\bartic\w*\s+temporo\s*mandibular\w*", " temporomandibular "),
    (r"\batm\b", " temporomandibular "),
    (r"\beeii\b", " extremidad inferior bilateral "), (r"\beess\b", " extremidad superior bilateral "),
    (r"\bext\.?\s*inf\w*\.?", " extremidad inferior "), (r"\bext\.?\s*sup\w*\.?", " extremidad superior "),
    (r"\bextremidades\b", " extremidad "), (r"\binferiores\b", " inferior "), (r"\bsuperiores\b", " superior "),
    (r"\bangio\s*-?\s*tac\b", " angiotc "), (r"\bangio\s*-?\s*tc\b", " angiotc "), (r"\bangiotac\b", " angiotc "),
    (r"\bangio\s*-?\s*rm\b", " angiorm "), (r"\bangioresonancia\b", " angiorm "),
    (r"\bartro\s*-?\s*tc\b", " artrotc "), (r"\bartro\s*-?\s*tac\b", " artrotc "),
    (r"\bartro\s*-?\s*rm\b", " artrorm "), (r"\bartro\s*-?\s*resonancia\b", " artrorm "),
    (r"\buro\s*-?\s*tac\b", " urotc "), (r"\buro\s*-?\s*tc\b", " urotc "),
    (r"\bcolangio\s*-?\s*rm\b", " colangiorm "),
    (r"\bsilla\s+turca\b", " sillaturca "), (r"\bfosa\s+posterior\b", " fosaposterior "),
    (r"\bpartes\s+blandas\b", " tejidoblando "), (r"\btejidos?\s+blandos?\b", " tejidoblando "),
    (r"\bcavidades\s+perinasales\b", " senosparanasales "), (r"\bsenos\s+paranasales\b", " senosparanasales "),
    (r"\bcav\.?\s*perinasales\b", " senosparanasales "), (r"\bcavidades\b", " senosparanasales "),
    (r"\bparrilla\s+costal\b", " costilla "), (r"\bpared\s+costal\b", " paredtoracica "),
    (r"\bpared\s+tor[a-z]*\b", " paredtoracica "), (r"\bpared\s+abdominal\b", " paredabdominal "),
    (r"\btendon\s+de\s+aquiles\b", " tendon aquiles "), (r"\btunel\s+carpiano\b", " tunelcarpiano "),
    (r"\bcolumna\s+total\b", " columna vertebral "), (r"\bcol\.?\s+total\b", " columna vertebral "),
    (r"\btodo\s+el\s+cuerpo\b", " cuerpoentero "), (r"\bcuerpo\s+(entero|completo)\b", " cuerpoentero "),
    (r"\bvia\s+biliar\b", " viabiliar "), (r"\bvias\s+biliares\b", " viabiliar "),
    (r"\bvasos\s+de\s+cuello\b", " vasoscuello "), (r"\bpiso\s+pelviano\b", " pisopelviano "),
    (r"\bprimer\s+ortejo\b", " primerortejo "), (r"\bhallux\b", " primerortejo "),
    (r"\bcuarto\s+ortejo\b", " ortejo "), (r"\bsegundo\s+ortejo\b", " ortejo "), (r"\btercer\s+ortejo\b", " ortejo "),
    (r"\bquinto\s+ortejo\b", " ortejo "),
    (r"\bdedos?\s+de\s+(los\s+)?pies?\b", " ortejo "), (r"\bdedos?\s+del\s+pie\b", " ortejo "),
    (r"\bdedos?\s+(de\s+(la\s+)?)?manos?\b", " dedo "),
    (r"\bmedio\s+de\s+contraste\b", " contraste "),
    (r"\bsin\s+y\s+con\s+contraste\b", " concontraste sincontraste "),
    (r"\bcon\s+y\s+sin\s+contraste\b", " concontraste sincontraste "),
    (r"\bcon\s+contraste\b", " concontraste "), (r"\bsin\s+contraste\b", " sincontraste "),
    (r"\bc/\s*cte\b", " concontraste "),
    (r"\bmulti\s*parametric[ao]\b", " multiparametrica "),
]

# token -> token canónico ('' = descartar)
TOKENS = {
    # modalidad
    "rx": "@rx", "radiografia": "@rx", "radiografias": "@rx", "radiologia": "@rx",
    "eco": "@eco", "ecotomografia": "@eco", "ecografia": "@eco", "ecotomografias": "@eco", "us": "@eco",
    "ultrasonido": "@eco", "eco.doppler": "@eco", "ecodoppler": "@eco", "eco.elastografia": "@eco",
    "tc": "@tc", "tac": "@tc", "scanner": "@tc", "escaner": "@tc",
    "angiotc": "@angiotc", "artrotc": "artrografia", "urotc": "@tc", "artro": "artrografia",
    "rm": "@rm", "resonancia": "@rm", "rnm": "@rm", "artrorm": "artrografia", "colangiorm": "colangio",
    "angiorm": "@angiorm",
    "mamografia": "@mg", "mamografias": "@mg", "mg": "@mg", "mx": "@mg", "tomosintesis": "tomosintesis",
    "densitometria": "@dxa",
    # lateralidad
    "derecho": "#der", "derecha": "#der", "der": "#der", "der.": "#der", "dcho": "#der", "dcha": "#der", "dere": "#der",
    "izquierdo": "#izq", "izquierda": "#izq", "izq": "#izq", "izq.": "#izq", "izqda": "#izq",
    "bilateral": "#bil", "bilat": "#bil", "ambos": "#bil", "ambas": "#bil", "bilaterales": "#bil",
    "unilateral": "#uni",
    # contraste
    "concontraste": "$con", "sincontraste": "$sin",
    # sinónimos de región
    "col": "columna", "col.": "columna", "cer": "cerebro", "cerebral": "cerebro", "encefalo": "cerebro",
    "craneo": "craneo", "rodillas": "rodilla", "tobillos": "tobillo", "hombros": "hombro", "caderas": "cadera",
    "codos": "codo", "munecas": "muneca", "manos": "mano", "pies": "pie", "calcaneos": "calcaneo",
    "dedos": "dedo", "ortejos": "ortejo", "orbitas": "orbita", "femures": "femur", "piernas": "pierna",
    "muslos": "muslo", "brazos": "brazo", "antebrazos": "antebrazo", "clavículas": "clavicula",
    "escapulas": "escapula", "costillas": "costilla", "costal": "costilla", "costales": "costilla",
    "abdominal": "abdomen", "pelviana": "pelvis", "pelviano": "pelvis", "pelvica": "pelvis", "pelvico": "pelvis",
    "renal": "rinon", "renales": "rinon", "rinones": "rinon", "vesical": "vejiga", "vesicula": "vesicula",
    "tiroidea": "tiroides", "tiroideo": "tiroides", "testicular": "escroto", "testiculo": "escroto",
    "testiculos": "escroto", "escrotal": "escroto", "mamaria": "mama", "mamario": "mama", "mamas": "mama",
    "toracica": "torax", "toracico": "torax", "cervical": "cervical", "dorsal": "torax",
    "lumbosacra": "lumbar", "sacroiliacas": "sacroiliaca", "sacroiliaco": "sacroiliaca",
    "hepatica": "higado", "hepatico": "higado", "esplenica": "bazo", "pancreatica": "pancreas",
    "cardiaca": "corazon", "cardiaco": "corazon", "corazon": "corazon", "cuello": "cuello",
    "cervicales": "cervical", "carotideo": "carotida", "carotidas": "carotida", "carotidea": "carotida",
    "venoso": "vena", "venosa": "vena", "venas": "vena", "arterial": "arteria", "arterias": "arteria",
    "axila": "axila", "axilar": "axila", "axilares": "axila", "inguinal": "ingle", "glutea": "gluteo",
    "gluteos": "gluteo", "obstetrica": "obstetrica", "obstetrico": "obstetrica", "prostatica": "prostata",
    "transvaginal": "transvaginal", "endovaginal": "transvaginal", "transrectal": "transrectal",
    "parotidas": "parotida", "salivales": "salival", "hipofisis": "sillaturca", "orbitas.": "orbita",
    "peñasco": "temporal", "penascos": "temporal", "oidos": "temporal", "oido": "temporal",
    "huesos": "hueso", "osea": "hueso", "oseo": "hueso", "oseas": "hueso", "esqueleto": "hueso",
    "articulaciones": "articulacion", "articular": "articulacion",
    "pulmonar": "pulmon", "pulmones": "pulmon", "aortica": "aorta", "intestinal": "intestino",
    "hombro.": "hombro", "torax.": "torax",
    "humero": "brazo", "femur": "muslo", "ulna": "antebrazo", "cubito": "antebrazo",
    "indice": "dedo", "medio": "dedo", "anular": "dedo", "menique": "dedo", "segundo": "", "tercer": "",
    "cuarto": "", "quinto": "", "malar": "cigomatico", "malares": "cigomatico", "rinofaringe": "nasofaringe",
    "arterio": "arteria", "art": "arteria", "extrem": "extremidad", "inf": "inferior", "sup": "superior",
    "ven": "vena", "suprarenales": "suprarrenal", "suprarrenales": "suprarrenal", "glandulas": "glandula",
    "aspiracion": "puncion", "paaf": "puncion", "completa": "", "completas": "", "completo": "",
    "cerv": "cervical", "carotideo": "carotida", "doppler": "%doppler", "bajo": "",
    "artic": "articulacion", "artic.": "articulacion", "acromioclaviculares": "acromioclavicular",
    "antepies": "antepie", "degado": "delgado", "lumbosacro": "lumbar", "dorsolumbar": "torax lumbar",
    "sacrococcigea": "sacro coccix", "coxis": "coccix", "sacra": "sacro", "difusion": "difusion",
    # descartables
    "de": "", "del": "", "la": "", "el": "", "los": "", "las": "", "y": "", "e": "", "o": "", "en": "",
    "con": "", "sin": "", "para": "", "por": "", "a": "", "al": "", "-": "", "+": "", "un": "", "una": "",
    "simple": "", "digital": "", "ar": "", "adv": "", "t": "", "proy": "", "proy.": "", "proyeccion": "",
    "proyecciones": "", "views": "", "view": "", "ev": "", "contraste": "",
}

# modificadores CAT que no tienen equivalente en LOINC (se informan, no se usan para buscar)
MODIFICADORES = {
    "anestesia": "anestesia", "ped": "pediátrico", "ped.": "pediátrico", "pediatrico": "pediátrico",
    "pediatrica": "pediátrico", "pediatricos": "pediátrico", "nino": "pediátrico", "adulto": "adulto",
    "portatil": "portátil", "port": "portátil", "port.": "portátil", "dr.": "médico", "stroke": "stroke",
    "masculino": "masculino", "masculina": "masculino", "femenina": "femenina", "femenino": "femenina", "urgencia": "urgencia",
}

ADMINISTRATIVO = re.compile(
    r"digitaliz|examenes anteriores|complement|post procedimiento|prueba|adicional|adicion\b|"
    r"apoyo|secuencia|informe|lectura|segunda opinion|reconstruccion|copia|grabacion", re.I)

FAMILIA_MANUAL = [
    (r"^(eco|us)\s+guia\b", "@eco-guia"), (r"^tc\s+guia\b", "@tc-guia"), (r"^rm\s+guia\b", "@rm-guia"),
    (r"^angiotc\b", "@angiotc"), (r"^angiorm\b", "@angiorm"), (r"^(artrotc|urotc|tc)\b", "@tc"),
    (r"^(colangiorm|rm)\b", "@rm"), (r"^(rx|rx\.slot|rx\.|escanograma|proyecciones)\b", "@rx"),
    (r"^(eco|us)\b", "@eco"), (r"^(mg|mamografia|tomosintesis)\b", "@mg"), (r"^densitometria\b", "@dxa"),
    (r"^guia\s+tc\b", "@tc-guia"), (r"^guia\s+rm\b", "@rm-guia"), (r"^guia\s+(eco|us)\b", "@eco-guia"),
    (r"^eco\s+guia\b", "@eco-guia"), (r"^tc\s+guia\b", "@tc-guia"), (r"^(rf|rfa)\s+guia\b", "@guia"),
    (r"^(rf|rfa)\b", "@rf"),
]
SECCION_A_FAMILIA = {"CR": "@rx", "DX": "@rx", "CT": "@tc", "MR": "@rm", "US": "@eco", "MG": "@mg"}
FAMILIAS_COMPATIBLES = {
    "@rx": {"@rx", "@rf"}, "@eco": {"@eco", "@eco-guia"}, "@tc": {"@tc", "@angiotc", "@tc-guia"},
    "@angiotc": {"@angiotc", "@tc"}, "@rm": {"@rm", "@angiorm", "@rm-guia"}, "@angiorm": {"@angiorm", "@rm"},
    "@mg": {"@mg"}, "@dxa": {"@dxa"},
}
PROCEDIMIENTO = re.compile(r"puncion|biopsia|marcacion|drenaje|infiltracion|aspiracion|guia|bajo", re.I)


def analizar(texto):
    """Devuelve (familia, lateralidad, contraste, tokens_region, modificadores) de un nombre."""
    t = " " + sin_tildes(texto) + " "
    t = t.replace("ñ", "n")
    for pat, rep in FRASES:
        t = re.sub(pat, rep, t)
    t = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", t)           # ap-l, abdomen-pelvis
    crudos = re.findall(r"[a-z0-9@#$_.+]+", t)
    familia, lat, contr, region, mods = None, set(), set(), [], set()
    for tok in crudos:
        tok = tok.strip(".") if tok not in TOKENS else tok
        if tok in MODIFICADORES:
            mods.add(MODIFICADORES[tok]); continue
        c = TOKENS.get(tok, tok)
        if " " in c:
            region.extend(TOKENS.get(x, x) for x in c.split())
            continue
        for _ in range(3):
            if c in TOKENS and TOKENS[c] != c:
                c = TOKENS[c]
            else:
                break
        if c == "" or re.fullmatch(r"\d+|[a-z]", c) or c in {"ap", "pa", "l", "lat", "lateral", "oblicua", "oblicuas",
                                                            "funcionales", "axial", "axiales", "o", "outlet", "obl", "obl.", "towne"}:
            continue
        if c.startswith("@"):
            if familia is None or (c in ("@angiotc", "@angiorm") and familia in ("@tc", "@rm")):
                familia = c
        elif c.startswith("#"):
            lat.add(c)
        elif c.startswith("$") or c.startswith("%"):
            contr.add(c)
        else:
            region.append(c)
    if "#bil" in lat:
        lat = {"#bil"}
    elif {"#der", "#izq"} <= lat:
        lat = {"#bil"}
    for r in REGION_POR_DEFECTO.get(familia, []):
        if r not in region:
            region.append(r)
    return familia, (next(iter(lat)) if len(lat) == 1 else None), frozenset(contr), region, mods


REGION_POR_DEFECTO = {"@mg": ["mama"], "@dxa": ["hueso"]}

LAT_TXT = {"#der": "derecha", "#izq": "izquierda", "#bil": "bilateral", "#uni": "unilateral", None: ""}

# ------------------------------------------------------------------ carga


def leer_cat(ruta):
    ws = openpyxl.load_workbook(ruta, read_only=True, data_only=True).worksheets[0]
    seccion, vistos, salida = None, {}, []
    for fila in ws.iter_rows(values_only=True):
        if not fila or not fila[0]:
            continue
        cod = str(fila[0]).strip()
        if (len(fila) < 2 or fila[1] is None) and len(cod) <= 3:
            seccion = cod
            continue
        if len(fila) > 2 and fila[2] == "RAD_CAT":
            if cod in vistos:
                vistos[cod]["secciones"].append(seccion)
                continue
            r = {"codigo": cod, "nombre": str(fila[1]).strip(), "secciones": [seccion]}
            vistos[cod] = r
            salida.append(r)
    return salida


def leer_manual(ruta):
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    filas = wb["Conceptos"].iter_rows(values_only=True)
    cab = next(filas)
    ix = {c: i for i, c in enumerate(cab)}
    conceptos = []
    for f in filas:
        if not f[ix["id"]]:
            continue
        conceptos.append({"id": str(f[ix["id"]]), "nombre": f[ix["nombre_es"]] or f[ix["display_name"]],
                          "nombre_en": f[ix["nombre_en"]] or "", "retired": f[ix["retired"]]})
    # LOINC (SAME-AS) y FONASA por concepto, desde la hoja Mapeos
    filas = wb["Mapeos"].iter_rows(values_only=True)
    cab = next(filas)
    ix = {c: i for i, c in enumerate(cab)}
    loinc, fonasa = collections.defaultdict(list), collections.defaultdict(set)
    for f in filas:
        src, mt, de, a = f[ix["to_source_name"]], f[ix["map_type"]], f[ix["from_concept_code"]], f[ix["to_concept_code"]]
        if mt == "SAME-AS" and src == "LOINC":
            loinc[de].append(a)
        elif mt == "NARROWER-THAN" and src and src.startswith("FONASA"):
            fonasa[de].add(f"{src}:{a}")
    for c in conceptos:
        c["loinc"] = ", ".join(loinc.get(c["id"], []))
        c["fonasa"] = ", ".join(sorted(fonasa.get(c["id"], [])))
    return [c for c in conceptos if not c["retired"]]


def familia_manual(nombre):
    n = sin_tildes(nombre)
    for pat, fam in FAMILIA_MANUAL:
        if re.search(pat, n):
            return fam
    if re.search(r"\bguia\b", n):
        return "@guia"
    return "@otro"


# ------------------------------------------------------------------ matching


def puntaje(cat, man):
    """Similitud de región (0-100) + ajustes por lateralidad y contraste."""
    rc, rm = " ".join(sorted(set(cat["region"]))), " ".join(sorted(set(man["region"])))
    if not rc or not rm:
        return 0, 0
    base = fuzz.token_set_ratio(rc, rm)
    # penaliza que el concepto del manual agregue muchas regiones/estructuras extra
    extra = len(set(man["region"]) - set(cat["region"]))
    faltan = len(set(cat["region"]) - set(man["region"]))
    estricto = max(0, 100 - 12 * extra - 20 * faltan)
    region = 0.6 * base + 0.4 * estricto
    aj = 0
    if cat["lat"] == "#uni" and man["lat"] in ("#der", "#izq", "#uni"):
        aj += 6
    elif cat["lat"] and man["lat"] == cat["lat"]:
        aj += 8
    elif cat["lat"] and man["lat"] and man["lat"] != cat["lat"]:
        aj -= 25
    elif cat["lat"] and not man["lat"]:
        aj -= 6
    elif not cat["lat"] and man["lat"]:
        aj -= 8
    cc, mc = {x for x in cat["contr"] if x[0] == "$"}, {x for x in man["contr"] if x[0] == "$"}
    if cc:
        aj += 6 if mc == cc else -6
    else:
        aj += 2 if not mc else (-5 if "$con" in mc and "$sin" not in mc else 0)
    cd, md = "%doppler" in cat["contr"], "%doppler" in man["contr"]
    aj += 5 if (cd and md) else (-4 if cd != md else 0)
    if cat["fam"] in ("@angiotc", "@angiorm") and man["fam"] not in ("@angiotc", "@angiorm"):
        aj -= 10
    if cat["fam"] in ("@tc", "@rm") and man["fam"] in ("@angiotc", "@angiorm"):
        aj -= 15
    if man["fam"] == "@rf" and cat["fam"] == "@rx":
        aj -= 5
    if man["fam"] in ("@tc-guia", "@eco-guia", "@rm-guia") and not cat["proc"]:
        aj -= 30
    if cat["proc"] and man["fam"] not in ("@tc-guia", "@eco-guia", "@rm-guia"):
        aj -= 10
    return region, region + aj


def clasificar(cat, mejor, region, total):
    if cat["admin"]:
        return "Administrativo"
    if mejor is None or region < 60:
        return "No cubierto"
    lat_ok = (cat["lat"] is None) or (mejor["lat"] == cat["lat"]) or \
        (cat["lat"] == "#uni" and mejor["lat"] in ("#der", "#izq"))
    cc = {x for x in cat["contr"] if x[0] == "$"}
    contr_ok = (not cc) or ({x for x in mejor["contr"] if x[0] == "$"} == cc)
    faltan = set(cat["region"]) - set(mejor["region"])
    angio_ok = not (cat["fam"] in ("@angiotc", "@angiorm") and mejor["fam"] not in ("@angiotc", "@angiorm"))
    if region >= 88 and lat_ok and contr_ok and angio_ok and not faltan:
        return "Cubierto"
    if region >= 80:
        return "Parcial"
    return "Revisar"


def motivo(cat, mejor, region):
    if mejor is None:
        return "sin conceptos de la misma modalidad"
    m = []
    if cat["lat"] and mejor["lat"] != cat["lat"] and not (cat["lat"] == "#uni" and mejor["lat"] in ("#der", "#izq")):
        m.append(f"lateralidad CAT={LAT_TXT[cat['lat']]} / manual={LAT_TXT[mejor['lat']] or 'sin lateralidad'}")
    if {x for x in cat["contr"] if x[0] == "$"} - mejor["contr"]:
        m.append("contraste distinto")
    if cat["fam"] in ("@angiotc", "@angiorm") and mejor["fam"] not in ("@angiotc", "@angiorm"):
        m.append("el CAT es angiografía y el candidato no")
    falt = sorted(set(cat["region"]) - set(mejor["region"]))
    if falt:
        m.append("términos CAT no encontrados: " + ", ".join(falt))
    if cat["mods"]:
        m.append("modificadores sin equivalente LOINC: " + ", ".join(sorted(cat["mods"])))
    return "; ".join(m)


def mapear(cats, manual):
    por_fam = collections.defaultdict(list)
    for c in manual:
        fam_txt, lat, contr, region, mods = analizar(c["nombre"])
        c.update(fam=familia_manual(c["nombre"]), lat=lat, contr=contr, region=region)
        por_fam[c["fam"]].append(c)
    res = []
    for cat in cats:
        fam, lat, contr, region, mods = analizar(cat["nombre"])
        fam = fam or SECCION_A_FAMILIA.get(cat["secciones"][0], "@rx")
        cat.update(fam=fam, lat=lat, contr=contr, region=region, mods=mods,
                   admin=bool(ADMINISTRATIVO.search(sin_tildes(cat["nombre"]))),
                   proc=bool(PROCEDIMIENTO.search(sin_tildes(cat["nombre"]))))
        if cat["proc"]:
            fams = {fam, fam.replace("@angio", "@") + "-guia", "@guia"}
        else:
            fams = FAMILIAS_COMPATIBLES.get(fam, {fam})
        candidatos = []
        for f in fams:
            for m in por_fam.get(f, []):
                r, t = puntaje(cat, m)
                if r > 0:
                    candidatos.append((t, r, len(m["nombre"]), m))
        candidatos.sort(key=lambda x: (-x[0], x[2]))
        top = candidatos[:3]
        mejor = top[0][3] if top else None
        region_sc = top[0][1] if top else 0
        estado = clasificar(cat, mejor, region_sc, top[0][0] if top else 0)
        res.append({"cat": cat, "top": top, "estado": estado, "region": region_sc,
                    "motivo": motivo(cat, mejor, region_sc)})
    return res


# ------------------------------------------------------------------ salida

COLORES = {"Cubierto": "C6EFCE", "Parcial": "FFEB9C", "Revisar": "FCE4D6", "No cubierto": "FFC7CE",
           "Administrativo": "D9D9D9"}
MODALIDAD_TXT = {"@rx": "RX", "@eco": "ECO", "@tc": "TC", "@angiotc": "AngioTC", "@rm": "RM",
                 "@angiorm": "AngioRM", "@mg": "MG", "@dxa": "Densitometría"}


def hoja_tabla(wb, titulo, cab, filas, anchos, col_estado=None):
    ws = wb.create_sheet(titulo)
    ws.append(cab)
    for f in filas:
        ws.append(f)
    for i, w in enumerate(anchos, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    if filas:
        ref = f"A1:{get_column_letter(len(cab))}{len(filas) + 1}"
        t = Table(displayName=re.sub(r"\W", "_", titulo), ref=ref)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        ws.add_table(t)
    if col_estado is not None:
        for fila in ws.iter_rows(min_row=2, min_col=col_estado, max_col=col_estado):
            c = fila[0]
            if c.value in COLORES:
                c.fill = PatternFill("solid", fgColor=COLORES[c.value])
    return ws


def escribir(res, ruta):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    cab = ["codigo_cat", "nombre_cat", "seccion_cat", "modalidad", "lateralidad", "estado", "similitud_region",
           "motivo", "manual_id", "manual_nombre", "manual_loinc", "manual_fonasa",
           "alt2_id", "alt2_nombre", "alt3_id", "alt3_nombre", "decision_revisor", "comentario_revisor"]
    filas = []
    for r in res:
        c, top = r["cat"], r["top"]
        alt = lambda k, campo: top[k][3][campo] if len(top) > k else None
        filas.append([c["codigo"], c["nombre"], "/".join(s or "" for s in c["secciones"]),
                      MODALIDAD_TXT.get(c["fam"], c["fam"]), LAT_TXT[c["lat"]], r["estado"], round(r["region"]),
                      r["motivo"], alt(0, "id"), alt(0, "nombre"), alt(0, "loinc"), alt(0, "fonasa"),
                      alt(1, "id"), alt(1, "nombre"), alt(2, "id"), alt(2, "nombre"), None, None])
    orden = {"No cubierto": 0, "Revisar": 1, "Parcial": 2, "Cubierto": 3, "Administrativo": 4}
    filas.sort(key=lambda f: (orden[f[5]], f[3], f[1]))

    # Resumen
    ws = wb.create_sheet("Resumen")
    ws.append(["Mapeo códigos CAT → Manual de Imágenes FONASA (OCL)"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"{len(res)} códigos CAT únicos comparados contra el manual. Mapeo heurístico: revisar antes de usar."])
    ws.append([])
    estados = ["Cubierto", "Parcial", "Revisar", "No cubierto", "Administrativo"]
    ws.append(["Modalidad"] + estados + ["Total"])
    for c in ws[4]:
        c.font = Font(bold=True)
    conteo = collections.Counter((f[3], f[5]) for f in filas)
    for mod in sorted({f[3] for f in filas}):
        fila = [mod] + [conteo[(mod, e)] for e in estados]
        ws.append(fila + [sum(fila[1:])])
    tot = [sum(conteo[(m, e)] for m in {f[3] for f in filas}) for e in estados]
    ws.append(["Total"] + tot + [sum(tot)])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True)
    for i, e in enumerate(estados, 2):
        ws.cell(row=4, column=i).fill = PatternFill("solid", fgColor=COLORES[e])
    ws.append([])
    ayuda = [
        ("Cubierto", "Mismo tipo de examen, región y lateralidad (y contraste si el CAT lo indica); todas las estructuras del CAT están en el concepto."),
        ("Parcial", "La región existe en el manual pero cambia la lateralidad, el contraste o algún detalle."),
        ("Revisar", "Hay un candidato con similitud media: decidir manualmente."),
        ("No cubierto", "No se encontró en el manual un examen de la misma modalidad y región."),
        ("Administrativo", "No es un examen de imagen (digitalización, complementos, proyecciones adicionales…)."),
    ]
    for e, txt in ayuda:
        ws.append([e, txt])
        ws.cell(row=ws.max_row, column=1).fill = PatternFill("solid", fgColor=COLORES[e])
    ws.append([])
    ws.append(["Modificadores CAT como anestesia, pediátrico o portátil no existen en LOINC: se informan en 'motivo'."])
    ws.column_dimensions["A"].width = 16
    for col in "BCDEFG":
        ws.column_dimensions[col].width = 14

    anchos = [16, 42, 9, 10, 11, 14, 10, 50, 10, 55, 12, 30, 10, 45, 10, 45, 16, 30]
    hoja_tabla(wb, "Mapeo", cab, filas, anchos, col_estado=6)
    no_cub = [f for f in filas if f[5] in ("No cubierto", "Revisar")]
    hoja_tabla(wb, "No_cubiertos", cab, no_cub, anchos, col_estado=6)
    for ws in wb.worksheets[1:]:
        for fila in ws.iter_rows(min_row=2):
            for c in fila:
                c.alignment = Alignment(vertical="top", wrap_text=c.column in (2, 8, 10))
    wb.save(ruta)
    return collections.Counter(f[5] for f in filas)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cat", required=True)
    ap.add_argument("--manual", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = mapear(leer_cat(a.cat), leer_manual(a.manual))
    print(escribir(res, a.out))
