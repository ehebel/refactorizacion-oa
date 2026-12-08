// Fuente única de datos: según OCL_Config[Modo] lee el ZIP local o la API.
// Los campos del registro se evalúan de forma perezosa: cada tabla sólo descarga lo que usa.
let
    Cfg         = OCL_Config,
    RutaVersion = "orgs/" & Cfg[Org] & "/sources/" & Cfg[Source] & "/" & Cfg[Version] & "/",
    Resultado =
        if Cfg[Modo] = "Local" then
            let E = fnUnzipExport(File.Contents(Cfg[RutaZip])) in
            [
                Origen    = "Local: " & Cfg[RutaZip],
                Version   = Record.RemoveFields(E, {"concepts", "mappings"}, MissingField.Ignore),
                Conceptos = E[concepts],
                Mapeos    = E[mappings]
            ]
        else if Cfg[Modo] = "API" then
            [
                Origen    = "API: " & Cfg[BaseUrl] & "/" & RutaVersion,
                Version   = fnOCLGet(RutaVersion),
                Conceptos = fnOCLGetAll(RutaVersion & "concepts/"),
                Mapeos    = fnOCLGetAll(RutaVersion & "mappings/")
            ]
        else
            error "OCL_Config[Modo] debe ser ""Local"" o ""API"""
in
    Resultado
