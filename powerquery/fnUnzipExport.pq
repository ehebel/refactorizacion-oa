// Lee el ZIP de exportación de OCL (contiene un único export.json) y devuelve el JSON parseado.
// Power Query no trae descompresor ZIP, así que se lee la cabecera local del archivo a mano.
(zip as binary) as any =>
let
    Bytes = Binary.Buffer(zip),
    U16   = BinaryFormat.ByteOrder(BinaryFormat.UnsignedInteger16, ByteOrder.LittleEndian),
    U32   = BinaryFormat.ByteOrder(BinaryFormat.UnsignedInteger32, ByteOrder.LittleEndian),
    Cabecera = BinaryFormat.Record([
        Firma = U32, VersionMin = U16, Flags = U16, Metodo = U16, Hora = U16, Fecha = U16,
        CRC = U32, TamComprimido = U32, TamOriginal = U32, LargoNombre = U16, LargoExtra = U16
    ]),
    H = Cabecera(Binary.Range(Bytes, 0, 30)),
    Validado =
        if H[Firma] <> 0x04034b50 then error "El archivo no es un ZIP válido"
        else if Number.BitwiseAnd(H[Flags], 8) <> 0 then error "ZIP con 'data descriptor' no soportado"
        else H,
    Inicio    = 30 + Validado[LargoNombre] + Validado[LargoExtra],
    Datos     = Binary.Range(Bytes, Inicio, Validado[TamComprimido]),
    Contenido = if Validado[Metodo] = 8 then Binary.Decompress(Datos, Compression.Deflate) else Datos
in
    Json.Document(Contenido, 65001)
