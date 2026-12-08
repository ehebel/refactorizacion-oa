// Configuración general. Cambia "Modo" para trabajar en línea o fuera de línea.
[
    BaseUrl  = "https://api.openconceptlab.org",
    Org      = "MINSALQA",
    Source   = "manual-imagenes-fonasa-test",
    Version  = "v0.0.2",          // también acepta "HEAD" o "latest"

    // "Local" = lee el ZIP exportado (sin internet).
    // "API"   = descarga todo desde OCL (≈58 llamadas paginadas, 5-8 min).
    Modo     = "Local",

    // ZIP de exportación de OCL (el que se descarga desde .../v0.0.2/export/)
    RutaZip  = "/Users/estebanhebel/dev/RefactorOA/orgs_MINSALQA_sources_manual-imagenes-fonasa-test_v0.0.2_2026-11-24_153120.zip",

    PageSize = 1000                // máximo recomendado por OCL
]
