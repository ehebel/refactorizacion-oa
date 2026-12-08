// GET autenticado contra la API de OCL. Devuelve el JSON ya parseado.
// Usa RelativePath/Query para que la actualización funcione también en Power BI Service.
(rutaRelativa as text, optional consulta as nullable record) as any =>
let
    Cfg  = OCL_Config,
    Resp = Web.Contents(
        Cfg[BaseUrl],
        [
            RelativePath = rutaRelativa,
            Query        = if consulta = null then [] else consulta,
            Headers      = [Authorization = "Token " & OCL_Token, Accept = "application/json"],
            Timeout      = #duration(0, 0, 10, 0)
        ]
    )
in
    Json.Document(Resp, 65001)
