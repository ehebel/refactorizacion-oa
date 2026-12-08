let
    Lista = OCL_Export[Conceptos],

    // nombre preferido para un idioma (o el primero disponible en ese idioma)
    Nombre = (nombres as nullable list, idioma as text) as nullable text =>
        let
            DelIdioma  = List.Select(if nombres = null then {} else nombres, each _[locale]? = idioma),
            Preferidos = List.Select(DelIdioma, each _[locale_preferred]? = true),
            Elegido    = List.First(Preferidos, List.First(DelIdioma, null))
        in
            if Elegido = null then null else Elegido[name],

    Filas = List.Transform(Lista, (c) => [
        id            = c[id],
        display_name  = c[display_name]?,
        nombre_es     = Nombre(c[names]?, "es"),
        nombre_en     = Nombre(c[names]?, "en"),
        concept_class = c[concept_class]?,
        datatype      = c[datatype]?,
        retired       = c[retired]?,
        external_id   = c[external_id]?,
        extras        = if c[extras]? = null then null else Text.FromBinary(Json.FromValue(c[extras]), TextEncoding.Utf8),
        version       = c[version]?,
        updated_on    = try DateTimeZone.FromText(c[updated_on]) otherwise null,
        url           = c[url]?
    ]),
    Tabla = Table.FromRecords(Filas, null, MissingField.UseNull),
    Tipos = Table.TransformColumnTypes(Tabla, {
        {"id", type text}, {"display_name", type text}, {"nombre_es", type text}, {"nombre_en", type text},
        {"concept_class", type text}, {"datatype", type text}, {"retired", type logical},
        {"external_id", type text}, {"extras", type text}, {"version", type text},
        {"updated_on", type datetimezone}, {"url", type text}
    })
in
    Tipos
