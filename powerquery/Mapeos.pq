let
    Lista = OCL_Export[Mapeos],
    Filas = List.Transform(Lista, (m) => [
        id                = m[id],
        map_type          = m[map_type]?,
        from_concept_code = m[from_concept_code]?,
        from_concept_name = m[from_concept_name]?,
        from_source_owner = m[from_source_owner]?,
        from_source_name  = m[from_source_name]?,
        to_concept_code   = m[to_concept_code]?,
        to_concept_name   = m[to_concept_name]?,
        to_source_owner   = m[to_source_owner]?,
        to_source_name    = m[to_source_name]?,
        to_concept_url    = m[to_concept_url]?,
        retired           = m[retired]?,
        external_id       = m[external_id]?,
        version           = m[version]?,
        updated_on        = try DateTimeZone.FromText(m[updated_on]) otherwise null
    ]),
    Tabla = Table.FromRecords(Filas, null, MissingField.UseNull),
    Tipos = Table.TransformColumnTypes(Tabla, {
        {"id", type text}, {"map_type", type text},
        {"from_concept_code", type text}, {"from_concept_name", type text},
        {"from_source_owner", type text}, {"from_source_name", type text},
        {"to_concept_code", type text}, {"to_concept_name", type text},
        {"to_source_owner", type text}, {"to_source_name", type text}, {"to_concept_url", type text},
        {"retired", type logical}, {"external_id", type text}, {"version", type text},
        {"updated_on", type datetimezone}
    })
in
    Tipos
