// Todos los nombres (sinónimos, traducciones) de cada concepto: una fila por nombre.
let
    Lista = OCL_Export[Conceptos],
    Filas = List.Combine(List.Transform(Lista, (c) =>
        List.Transform(if c[names]? = null then {} else c[names], (n) => [
            concept_id       = c[id],
            locale           = n[locale]?,
            name             = n[name]?,
            name_type        = n[name_type]?,
            locale_preferred = n[locale_preferred]?,
            retired          = n[retired]?
        ])
    )),
    Tabla = Table.FromRecords(Filas, null, MissingField.UseNull),
    Tipos = Table.TransformColumnTypes(Tabla, {
        {"concept_id", type text}, {"locale", type text}, {"name", type text},
        {"name_type", type text}, {"locale_preferred", type logical}, {"retired", type logical}
    })
in
    Tipos
