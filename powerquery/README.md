# Power Query – OCL `MINSALQA / manual-imagenes-fonasa-test / v0.0.2`

Cada archivo `.pq` es **una consulta**. En Excel (Datos › Obtener datos › Consulta en blanco) o Power BI
(Obtener datos › Consulta en blanco) crea una consulta por archivo, **con el mismo nombre del archivo**
(sin `.pq`), abre el *Editor avanzado* y pega el contenido.

Orden sugerido: `OCL_Token`, `OCL_Config`, `fnOCLGet`, `fnOCLGetAll`, `fnUnzipExport`, `OCL_Export`,
`Conceptos`, `Nombres`, `Mapeos`, `Control_Cambios`.

| Consulta | Qué hace | Cargar a hoja/modelo |
|---|---|---|
| `OCL_Token` | Token de OCL (parámetro, **en .gitignore**) | No |
| `OCL_Config` | Org, source, versión, modo `Local`/`API`, ruta del ZIP | No |
| `fnOCLGet` / `fnOCLGetAll` | Llamada autenticada + paginación (`limit=1000`, `verbose`, `includeRetired`) | No |
| `fnUnzipExport` | Lee el ZIP de exportación de OCL sin herramientas externas | No |
| `OCL_Export` | Elige la fuente según el modo | No |
| `Conceptos` | 1 fila por concepto (6.889) con nombre ES/EN | Sí |
| `Nombres` | 1 fila por nombre/traducción | Sí |
| `Mapeos` | 1 fila por mapeo (50.849) | Sí |
| `Control_Cambios` | Compara checksums de todas las versiones vs la configurada | Sí |

## Flujo de trabajo

1. **Fuera de línea** (por defecto): `Modo = "Local"` lee el ZIP exportado. No usa internet.
2. **¿Hay cambios?** Actualiza solo `Control_Cambios` (2 llamadas). Si alguna fila tiene `difiere = TRUE`
   hay una versión nueva o cambios sin publicar en `HEAD`.
3. **Actualizar**:
   - Descarga el nuevo ZIP desde `https://app.openconceptlab.org` (o `…/<versión>/export/`) y cambia
     `RutaZip` / `Version` en `OCL_Config`; **o**
   - pon `Modo = "API"` y actualiza todo (≈58 llamadas, 5–8 min). Luego guarda el libro: los datos quedan
     en las tablas y puedes volver a `Local` o simplemente no actualizar mientras estés sin conexión.

Notas
- Una versión *released* (p. ej. `v0.0.2`) no cambia nunca en OCL; los cambios aparecen en `HEAD` o en
  una versión nueva. Por eso `Control_Cambios` mira todas las versiones.
- Credenciales: al primer uso elige **Anónimo** para `https://api.openconceptlab.org` (el token va en la
  cabecera `Authorization`). Si aparece `Formula.Firewall`, define el nivel de privacidad como
  *Organizacional* para el archivo y la API.
