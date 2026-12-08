// Recorre todas las páginas de un listado de OCL (concepts/ o mappings/) y devuelve una lista de registros.
(rutaRelativa as text) as list =>
let
    Size    = OCL_Config[PageSize],
    Pagina  = (n as number) as list =>
        fnOCLGet(
            rutaRelativa,
            [limit = Text.From(Size), page = Text.From(n), verbose = "true", includeRetired = "true"]
        ),
    Paginas = List.Generate(
        () => [n = 1, datos = Pagina(1)],
        each List.Count([datos]) > 0,
        // si la página vino incompleta era la última: se corta sin otra llamada
        each [n = [n] + 1, datos = if List.Count([datos]) < Size then {} else Pagina([n] + 1)],
        each [datos]
    )
in
    List.Combine(Paginas)
