#!/usr/bin/env python3
"""Genera un libro Excel (.xlsx) con las consultas Power Query de esta carpeta ya incrustadas.

- Todas las consultas *.pq quedan en el libro (Datos > Consultas y conexiones).
- Conceptos, Nombres, Mapeos y Control_Cambios se cargan a hojas como tablas de consulta.
- Si se pasa --zip, las tablas se pre-llenan con el export local para usarlas sin actualizar.

Uso:
    python3 build_xlsx.py --out ../OCL_manual_imagenes_fonasa.xlsx [--zip <export.zip>]

Formato del paquete Power Query: [MS-QDEFF] (DataMashup en customXml/item1.xml).
"""
import argparse
import base64
import datetime as dt
import io
import json
import re
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

AQUI = Path(__file__).resolve().parent

# Orden en que se escriben las consultas en Section1.m
CONSULTAS = ["OCL_Token", "OCL_Config", "fnOCLGet", "fnOCLGetAll", "fnUnzipExport",
             "OCL_Export", "Conceptos", "Nombres", "Mapeos", "Control_Cambios"]
TIPO_RESULTADO = {"OCL_Token": "Text", "OCL_Config": "Record", "OCL_Export": "Record",
                  "fnOCLGet": "Function", "fnOCLGetAll": "Function", "fnUnzipExport": "Function"}

# Consultas que se cargan a hoja (columnas en el mismo orden que produce cada consulta M)
CARGADAS = {
    "Conceptos": ["id", "display_name", "nombre_es", "nombre_en", "concept_class", "datatype",
                  "retired", "external_id", "extras", "version", "updated_on", "url"],
    "Nombres": ["concept_id", "locale", "name", "name_type", "locale_preferred", "retired"],
    "Mapeos": ["id", "map_type", "from_concept_code", "from_concept_name", "from_source_owner",
               "from_source_name", "to_concept_code", "to_concept_name", "to_source_owner",
               "to_source_name", "to_concept_url", "retired", "external_id", "version", "updated_on"],
    "Control_Cambios": ["version", "released", "created_on", "updated_on", "checksum_standard",
                        "checksum_smart", "es_configurada", "difiere", "revisado_el"],
}

# Bloque "permission bindings" tomado de la plantilla oficial de Microsoft (connected-workbooks, MIT).
# Excel no puede validarlo en otra máquina y simplemente reinicia los permisos: es el comportamiento esperado.
PERMISSION_BINDINGS = base64.b64decode(
    "AQAAANCMnd8BFdERjHoAwE/Cl+sBAAAAbOqSUq78gUaJQ0xHGPW6/gAAAAACAAAAAAADZgAAwAAAABAAAADNgAaq5FB1iyI7rZsE/Gks"
    "AAAAAASAAACgAAAAEAAAAAfvuKZNnN/J5fgfAkNcUPJQAAAAg04IFU13XHotXQOEKUthDN4/cw8bi0Tsz3BflZQ90zh7nHVIpZ31RohY"
    "EY+qA6YWrRE8HMIJD/sVweE4sW2Lw6fdMp+2oxRW1QR+NbMSvhMUAAAA51MD4/KGQznLGggJWdgpaPFUDJs=")

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
XML_HDR = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_ILEGAL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")


def x(s):
    return escape(_ILEGAL.sub("", str(s)), {'"': "&quot;"})


# ---------------------------------------------------------------- Power Query (DataMashup)

def section1_m():
    partes = ["section Section1;"]
    for q in CONSULTAS:
        cuerpo = (AQUI / f"{q}.pq").read_text(encoding="utf-8").strip()
        partes.append(f"shared {q} =\n{cuerpo};")
    return "\r\n\r\n".join(partes).replace("\r\n", "\n").replace("\n", "\r\n")


def zip_bytes(archivos):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, datos in archivos.items():
            z.writestr(nombre, datos)
    return buf.getvalue()


def metadata_xml(filas_por_tabla, ahora):
    def entrada(t, v):
        return f'<Entry Type="{t}" Value="{x(v)}" />'

    items = ['<Item><ItemLocation><ItemType>AllFormulas</ItemType><ItemPath /></ItemLocation><StableEntries /></Item>']
    for q in CONSULTAS:
        e = [entrada("IsPrivate", "l0"), entrada("BufferNextRefresh", "l1"),
             entrada("FillToDataModelEnabled", "l0"), entrada("AddedToDataModel", "l0"),
             entrada("NameUpdatedAfterFill", "l0")]
        if q in CARGADAS:
            cols = CARGADAS[q]
            e += [entrada("ResultType", "sTable"), entrada("FillEnabled", "l1"),
                  entrada("FillObjectType", "sTable"), entrada("FillTarget", f"s{q}"),
                  entrada("FilledCompleteResultToWorksheet", "l1"),
                  entrada("FillCount", f"l{filas_por_tabla.get(q, 0)}"),
                  entrada("FillErrorCode", "sUnknown"), entrada("FillErrorCount", "l0"),
                  entrada("FillLastUpdated", f"d{ahora}"), entrada("FillStatus", "sComplete"),
                  entrada("FillColumnNames", "s" + json.dumps(cols))]
        else:
            e += [entrada("ResultType", "s" + TIPO_RESULTADO[q]), entrada("FillEnabled", "l0"),
                  entrada("FillObjectType", "sConnectionOnly")]
        items.append(f"<Item><ItemLocation><ItemType>Formula</ItemType><ItemPath>Section1/{q}</ItemPath>"
                     f"</ItemLocation><StableEntries>{''.join(e)}</StableEntries></Item>")
    return ('<?xml version="1.0" encoding="utf-8"?><LocalPackageMetadataFile '
            'xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f"<Items>{''.join(items)}</Items></LocalPackageMetadataFile>")


def datamashup_item(filas_por_tabla, ahora):
    paquete = zip_bytes({
        "[Content_Types].xml": '<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="text/xml" /><Default Extension="m" ContentType="application/x-ms-m" /></Types>',
        "Config/Package.xml": '<?xml version="1.0" encoding="utf-8"?><Package xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><Version>2.99.202.0</Version><MinVersion>2.21.0.0</MinVersion><Culture>es-CL</Culture></Package>',
        "Formulas/Section1.m": section1_m(),
    })
    permisos = ('﻿<?xml version="1.0" encoding="utf-8"?><PermissionList xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><CanEvaluateFuturePackages>false'
                '</CanEvaluateFuturePackages><FirewallEnabled>true</FirewallEnabled></PermissionList>').encode("utf-8")
    md_xml = ("﻿" + metadata_xml(filas_por_tabla, ahora)).encode("utf-8")
    contenido_vacio = b"PK\x05\x06" + b"\x00" * 18
    metadata = (struct.pack("<i", 0) + struct.pack("<i", len(md_xml)) + md_xml
                + struct.pack("<i", len(contenido_vacio)) + contenido_vacio)
    binario = b"".join([
        struct.pack("<i", 0),
        struct.pack("<i", len(paquete)), paquete,
        struct.pack("<i", len(permisos)), permisos,
        struct.pack("<i", len(metadata)), metadata,
        struct.pack("<i", len(PERMISSION_BINDINGS)), PERMISSION_BINDINGS,
    ])
    xml = ('<?xml version="1.0" encoding="utf-16"?><DataMashup xmlns="http://schemas.microsoft.com/DataMashup">'
           + base64.b64encode(binario).decode() + "</DataMashup>")
    return b"\xff\xfe" + xml.encode("utf-16-le")


# ---------------------------------------------------------------- datos de pre-llenado

def leer_export(ruta_zip):
    with zipfile.ZipFile(ruta_zip) as z:
        return json.loads(z.read("export.json"))


def nombre(ns, loc):
    d = [n for n in ns or [] if n.get("locale") == loc]
    p = [n for n in d if n.get("locale_preferred") is True]
    return (p or d or [{"name": None}])[0].get("name")


def filas_desde_export(E):
    conceptos = [[c.get("id"), c.get("display_name"), nombre(c.get("names"), "es"), nombre(c.get("names"), "en"),
                  c.get("concept_class"), c.get("datatype"), c.get("retired"), c.get("external_id"),
                  None if c.get("extras") is None else json.dumps(c["extras"], ensure_ascii=False, separators=(",", ":")),
                  c.get("version"), c.get("updated_on"), c.get("url")] for c in E["concepts"]]
    nombres = [[c.get("id"), n.get("locale"), n.get("name"), n.get("name_type"), n.get("locale_preferred"), n.get("retired")]
               for c in E["concepts"] for n in (c.get("names") or [])]
    mapeos = [[m.get(k) for k in CARGADAS["Mapeos"]] for m in E["mappings"]]
    return {"Conceptos": conceptos, "Nombres": nombres, "Mapeos": mapeos, "Control_Cambios": []}


# ---------------------------------------------------------------- hojas

def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def celda(ref, v, estilo=0):
    st = f' s="{estilo}"' if estilo else ""
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        return f'<c r="{ref}" t="b"{st}><v>{int(v)}</v></c>'
    if isinstance(v, (int, float)):
        return f'<c r="{ref}"{st}><v>{v}</v></c>'
    return f'<c r="{ref}" t="inlineStr"{st}><is><t xml:space="preserve">{x(v)}</t></is></c>'


def hoja_xml(filas, con_tabla, anchos=None, primera_negrita=False):
    out = [XML_HDR, f'<worksheet xmlns="{NS}" xmlns:r="{NS_R}">']
    if con_tabla:
        out.append('<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>')
    else:
        out.append('<sheetViews><sheetView tabSelected="1" workbookViewId="0"/></sheetViews>')
    if anchos:
        out.append("<cols>" + "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(anchos, 1)) + "</cols>")
    out.append("<sheetData>")
    for r, fila in enumerate(filas, 1):
        est = 1 if (primera_negrita and r == 1) else 0
        out.append(f'<row r="{r}">' + "".join(celda(f"{col(c)}{r}", v, est) for c, v in enumerate(fila, 1)) + "</row>")
    out.append("</sheetData>")
    if con_tabla:
        out.append('<tableParts count="1"><tablePart r:id="rId1"/></tableParts>')
    out.append("</worksheet>")
    return "".join(out)


INSTRUCCIONES = [
    ["OCL – MINSALQA / manual-imagenes-fonasa-test"],
    [""],
    ["Las consultas Power Query están en Datos › Consultas y conexiones."],
    ["Configuración: edita la consulta OCL_Config (Modo, Version, RutaZip)."],
    ["  Modo = \"Local\": lee el ZIP exportado de OCL, sin internet."],
    ["  Modo = \"API\": descarga todo desde api.openconceptlab.org con el token (≈58 llamadas, 5–8 min)."],
    ["Control_Cambios: clic derecho › Actualizar (requiere internet). Si alguna fila tiene difiere = VERDADERO, hay cambios en OCL."],
    ["Para actualizar los datos: Datos › Actualizar todo (o actualizar cada tabla)."],
    ["Al primer uso de la API, elige credencial Anónimo para https://api.openconceptlab.org (el token va en la cabecera)."],
    ["⚠️ El libro contiene el token de OCL en la consulta OCL_Token: no lo compartas."],
    [""],
]


def construir(salida, ruta_zip):
    ahora = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.0000000Z")
    datos = filas_desde_export(leer_export(ruta_zip)) if ruta_zip else {k: [] for k in CARGADAS}
    info = list(INSTRUCCIONES)
    if ruta_zip:
        info.append([f"Datos pre-cargados desde {Path(ruta_zip).name} el {ahora[:10]}."])
    else:
        info.append(["Las tablas están vacías: usa Datos › Actualizar todo."])

    hojas = [("Instrucciones", None)] + [(q, q) for q in CARGADAS]
    archivos = {}
    tipos = []
    defined = []
    conexiones = []
    filas_por_tabla = {}

    archivos["xl/worksheets/sheet1.xml"] = hoja_xml(info, False, [120], primera_negrita=True)
    for i, (q, cols) in enumerate(CARGADAS.items(), start=1):
        n = i + 1  # número de hoja / tabla
        filas = datos.get(q, [])
        filas_por_tabla[q] = len(filas)
        ultima = max(len(filas), 1) + 1
        ref = f"A1:{col(len(cols))}{ultima}"
        archivos[f"xl/worksheets/sheet{n}.xml"] = hoja_xml([cols] + (filas or [[]]), True, [18] * len(cols), primera_negrita=True)
        archivos[f"xl/worksheets/_rels/sheet{n}.xml.rels"] = (
            XML_HDR + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{REL}/table" Target="../tables/table{i}.xml"/></Relationships>')
        tcols = "".join(f'<tableColumn id="{k}" uniqueName="{k}" name="{x(c)}" queryTableFieldId="{k}"/>'
                        for k, c in enumerate(cols, 1))
        archivos[f"xl/tables/table{i}.xml"] = (
            XML_HDR + f'<table xmlns="{NS}" id="{i}" name="{q}" displayName="{q}" ref="{ref}" tableType="queryTable" '
            f'totalsRowShown="0"><autoFilter ref="{ref}"/><tableColumns count="{len(cols)}">{tcols}</tableColumns>'
            '<tableStyleInfo name="TableStyleMedium7" showFirstColumn="0" showLastColumn="0" showRowStripes="1" '
            'showColumnStripes="0"/></table>')
        archivos[f"xl/tables/_rels/table{i}.xml.rels"] = (
            XML_HDR + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{REL}/queryTable" Target="../queryTables/queryTable{i}.xml"/></Relationships>')
        qfields = "".join(f'<queryTableField id="{k}" name="{x(c)}" tableColumnId="{k}"/>' for k, c in enumerate(cols, 1))
        archivos[f"xl/queryTables/queryTable{i}.xml"] = (
            XML_HDR + f'<queryTable xmlns="{NS}" name="ExternalData_{i}" connectionId="{i}" autoFormatId="16" '
            'applyNumberFormats="0" applyBorderFormats="0" applyFontFormats="0" applyPatternFormats="0" '
            'applyAlignmentFormats="0" applyWidthHeightFormats="0">'
            f'<queryTableRefresh nextId="{len(cols) + 1}"><queryTableFields count="{len(cols)}">{qfields}'
            '</queryTableFields></queryTableRefresh></queryTable>')
        defined.append(f'<definedName name="ExternalData_{i}" localSheetId="{i}" hidden="1">{q}!$A$1:${col(len(cols))}${ultima}</definedName>')
        conexiones.append(
            f'<connection id="{i}" keepAlive="1" name="Consulta - {q}" description="Conexión a la consulta \'{q}\' del libro." '
            f'type="5" refreshedVersion="7" background="1" saveData="1"><dbPr connection="Provider=Microsoft.Mashup.OleDb.1;'
            f'Data Source=$Workbook$;Location={q};Extended Properties=&quot;&quot;" command="SELECT * FROM [{q}]"/></connection>')
        tipos += [f'<Override PartName="/xl/worksheets/sheet{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>',
                  f'<Override PartName="/xl/tables/table{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml"/>',
                  f'<Override PartName="/xl/queryTables/queryTable{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.queryTable+xml"/>']

    sheets = "".join(f'<sheet name="{nombre_h}" sheetId="{k}" r:id="rId{k}"/>' for k, (nombre_h, _) in enumerate(hojas, 1))
    nh = len(hojas)
    archivos["xl/workbook.xml"] = (
        XML_HDR + f'<workbook xmlns="{NS}" xmlns:r="{NS_R}"><bookViews><workbookView activeTab="0"/></bookViews>'
        f'<sheets>{sheets}</sheets><definedNames>{"".join(defined)}</definedNames><calcPr calcId="191029"/></workbook>')
    rels = [f'<Relationship Id="rId{k}" Type="{REL}/worksheet" Target="worksheets/sheet{k}.xml"/>' for k in range(1, nh + 1)]
    rels += [f'<Relationship Id="rId{nh + 1}" Type="{REL}/styles" Target="styles.xml"/>',
             f'<Relationship Id="rId{nh + 2}" Type="{REL}/connections" Target="connections.xml"/>',
             f'<Relationship Id="rId{nh + 3}" Type="{REL}/customXml" Target="../customXml/item1.xml"/>']
    archivos["xl/_rels/workbook.xml.rels"] = (
        XML_HDR + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(rels) + "</Relationships>")
    archivos["xl/styles.xml"] = (
        XML_HDR + f'<styleSheet xmlns="{NS}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/><family val="2"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/><family val="2"/></font></fonts>'
        '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles><dxfs count="0"/>'
        '<tableStyles count="0" defaultTableStyle="TableStyleMedium2" defaultPivotStyle="PivotStyleLight16"/></styleSheet>')
    archivos["xl/connections.xml"] = XML_HDR + f'<connections xmlns="{NS}">' + "".join(conexiones) + "</connections>"
    archivos["customXml/item1.xml"] = datamashup_item(filas_por_tabla, ahora)
    archivos["customXml/itemProps1.xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n<ds:datastoreItem ds:itemID="{778D1FE9-245E-4675-8659-7A4A9BE6BBE0}" '
        'xmlns:ds="http://schemas.openxmlformats.org/officeDocument/2006/customXml"><ds:schemaRefs>'
        '<ds:schemaRef ds:uri="http://schemas.microsoft.com/DataMashup"/></ds:schemaRefs></ds:datastoreItem>')
    archivos["customXml/_rels/item1.xml.rels"] = (
        XML_HDR + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXmlProps" '
        'Target="itemProps1.xml"/></Relationships>')
    titulos = "".join(f"<vt:lpstr>{h}</vt:lpstr>" for h, _ in hojas)
    archivos["docProps/app.xml"] = (
        XML_HDR + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>Microsoft Excel</Application>'
        f'<HeadingPairs><vt:vector size="2" baseType="variant"><vt:variant><vt:lpstr>Worksheets</vt:lpstr></vt:variant>'
        f'<vt:variant><vt:i4>{nh}</vt:i4></vt:variant></vt:vector></HeadingPairs>'
        f'<TitlesOfParts><vt:vector size="{nh}" baseType="lpstr">{titulos}</vt:vector></TitlesOfParts></Properties>')
    archivos["docProps/core.xml"] = (
        XML_HDR + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>OCL manual-imagenes-fonasa-test</dc:title>'
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{ahora[:19]}Z</dcterms:created></cp:coreProperties>')
    archivos["_rels/.rels"] = (
        XML_HDR + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        f'<Relationship Id="rId3" Type="{REL}/extended-properties" Target="docProps/app.xml"/></Relationships>')
    archivos["[Content_Types].xml"] = (
        XML_HDR + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '<Override PartName="/xl/connections.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.connections+xml"/>'
        '<Override PartName="/customXml/itemProps1.xml" ContentType="application/vnd.openxmlformats-officedocument.customXmlProperties+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        + "".join(tipos) + "</Types>")

    orden = ["[Content_Types].xml", "_rels/.rels"] + sorted(k for k in archivos if k not in ("[Content_Types].xml", "_rels/.rels"))
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for k in orden:
            v = archivos[k]
            z.writestr(k, v if isinstance(v, bytes) else v.encode("utf-8"))
    return filas_por_tabla


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--zip", help="ZIP de exportación de OCL para pre-llenar las tablas")
    a = ap.parse_args()
    print(construir(a.out, a.zip))
