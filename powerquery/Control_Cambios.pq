// Consulta liviana (2 llamadas) para saber si hay que volver a descargar.
// Compara la versión configurada con todas las versiones del source (incluida HEAD) usando los checksums de OCL.
// Si alguna fila tiene difiere = true, hay una versión nueva o cambios sin publicar en HEAD.
let
    Cfg        = OCL_Config,
    RutaSource = "orgs/" & Cfg[Org] & "/sources/" & Cfg[Source] & "/",
    Versiones  = fnOCLGet(RutaSource & "versions/", [limit = "100", verbose = "true"]),
    Actual     = fnOCLGet(RutaSource & Cfg[Version] & "/"),
    Chk        = (r as record, k as text) => try Record.Field(r[checksums], k) otherwise null,
    Filas = List.Transform(Versiones, (v) => [
        version             = v[id],
        released            = v[released]?,
        created_on          = try DateTimeZone.FromText(v[created_on]) otherwise null,
        updated_on          = try DateTimeZone.FromText(v[updated_on]) otherwise null,
        checksum_standard   = Chk(v, "standard"),
        checksum_smart      = Chk(v, "smart"),
        es_configurada      = v[id] = Actual[id],
        difiere             = Chk(v, "standard") <> Chk(Actual, "standard")
                              or Chk(v, "smart") <> Chk(Actual, "smart"),
        revisado_el         = DateTimeZone.UtcNow()
    ]),
    Tabla = Table.FromRecords(Filas),
    Tipos = Table.TransformColumnTypes(Tabla, {
        {"version", type text}, {"released", type logical},
        {"created_on", type datetimezone}, {"updated_on", type datetimezone},
        {"checksum_standard", type text}, {"checksum_smart", type text},
        {"es_configurada", type logical}, {"difiere", type logical}, {"revisado_el", type datetimezone}
    })
in
    Tipos
