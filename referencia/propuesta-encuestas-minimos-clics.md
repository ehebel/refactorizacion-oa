# Propuesta: solicitud de imagenología, encuestas y consentimiento con el mínimo de clics

Base: documento «Incorporación de solicitud de TC y Encuesta de medio de contraste en la OA» (partes 1 a 4).
Alcance: OA de Tomografía Computada (TC) y su encuesta de medio de contraste (MC), OA desde Urgencia (DAU),
OA de Radiografía (RX) y consentimiento informado del Hospital Villarrica.

---

## 1. Resumen

Lo que se pide es, en la práctica, **trasladar dos formularios en papel a la pantalla, tal como están**: la
solicitud de TC y la encuesta de MC. Si se implementa así, el médico tiene que responder entre 25 y 35
controles por cada TC con contraste. Gran parte de esos datos **ya están en el RCE**: edad, sexo, procedencia,
diagnósticos crónicos, fármacos recetados, creatinina, alergias y exámenes previos.

La alternativa se apoya en tres ideas:

1. **El examen elegido define el formulario.** Al elegir el examen (con su código LOINC, desde el selector de
   este proyecto) quedan determinados la modalidad, el policlínico de destino, si lleva contraste, la
   lateralidad y si corresponde la encuesta de tórax de alta resolución. El usuario no vuelve a declarar nada
   de eso.
2. **Lo que el sistema sabe, lo completa; el médico solo confirma.** Las respuestas que salen de la ficha se
   muestran precargadas, indicando de dónde vienen (por ejemplo, «Diabetes · CIE-10 E11 · HCE»).
3. **Al médico se le pregunta solo lo que no se sabe, y en un solo gesto.** Las preguntas de seguridad que
   ninguna fuente puede responder (reacción previa al MC, alergias tratadas, asma) se agrupan con un botón
   **«Paciente niega todos»**. Así la respuesta queda declarada explícitamente y no como un «No» por defecto.

Resultado estimado para una TC de abdomen y pelvis con contraste en una paciente ambulatoria de 62 años,
diabética y usuaria de metformina: **de unos 35 clics y 8 campos escritos a 6 clics y 1 búsqueda** (sección 6).

---

## 2. Análisis de los requerimientos

### Parte 1 · OA de TC y encuesta de MC (flujo ambulatorio: RCE → lápiz → +OA → Policlínico = TC)

| # | Requerimiento | Observación |
|---|---|---|
| 1.1 | Reemplazar el cuadro libre «Se requiere» por el formulario estructurado de TC: procedencia, prestaciones, uso de MC, encuesta de tórax AR, motivo, embarazo y exámenes previos | Correcto: hoy es texto libre y no se puede validar |
| 1.2 | Si se marca «Con MC», desplegar la encuesta de MC completa | La maqueta (imagen 10) ya cambia el papel: agrega «Asma» como antecedente respiratorio y la reacción se elige de una lista |
| 1.3 | La encuesta de tórax de alta resolución solo aparece si se marca 403013 | Visualización condicional, de acuerdo |
| 1.4 | La OA impresa debe verse igual que los formularios oficiales (orden + encuesta) | Esto es una plantilla de impresión, no de pantalla. Se pueden separar: la pantalla optimizada y la impresión idéntica al papel |

### Parte 2 · OA desde Urgencia (DAU)

| # | Requerimiento | Observación |
|---|---|---|
| 2.1 | Botón «Examen Imagenológico» en la barra de acciones de la atención de urgencia | La OA abre con Tipo de ingreso = Urgencia y Procedencia = Urgencia ya marcadas |
| 2.2 | Abre la misma OA de TC | Debería ser una única OA de imagenología (TC, RX, eco…) y no una por policlínico |

### Parte 3 · OA de Radiografía

| # | Requerimiento | Observación |
|---|---|---|
| 3.1 | Renombrar «Se requiere» a «Prestación solicitada» y agregar los ítems 2 a 7 | Es la misma estructura de la OA de TC, con otros nombres |
| 3.2 | Ítem 2 (unidad de origen): «Urgencia» automática desde el DAU y no seleccionable a mano en otros flujos | Se puede ir más allá: **todas** las unidades de origen se deducen del flujo o del ADT (ver sección 5) |
| 3.3 | Ítem 3 (datos de hospitalización) visible solo con Pabellón, MQI o UPC | Sala, cama y aislamiento ya están en la gestión de camas: se precargan |
| 3.4 | Obligatoriedad: 2, 4 y 7 siempre; 3 condicional; 5 y 6 opcionales | «Embarazo obligatorio siempre» obliga a responderlo también en hombres y niños. Se propone deducir «No aplica» |
| 3.5 | Validación al generar, con un listado de lo que falta | De acuerdo. Además, el botón «Generar» puede indicar cuántos campos faltan antes de que el usuario lo presione |

### Parte 4 · Consentimiento informado

| # | Requerimiento | Observación |
|---|---|---|
| 4.1 | En «Consentimiento», agregar la opción «Hospital Villarrica» con el formulario del hospital | El formato tiene datos que el sistema ya conoce: fecha, paciente, RUN, médico y procedimiento |
| 4.2 | Emitir el consentimiento completado y, si es un procedimiento, asociarlo al policlínico generado | Se propone generarlo **desde la misma OA** cuando el examen lo requiere, sin entrar al menú lateral |

### Problemas detectados en los formularios de origen

- **Códigos repetidos en la solicitud de TC.** 403007 aparece en Órbitas y en Cavidades perinasales; 403001 en
  Cerebro y en Perfusión cerebral; 403018 en Columna dorsal y en Angio-TC de extremidad superior.
- **Códigos repetidos en la solicitud de RX.** 0401031 se usa para cavidades, huesos propios y mandíbula;
  0401043 para dos proyecciones de columna cervical; 0401060 para hombro, fémur y pierna.

  El código Fonasa es un **código de arancel**, no identifica el examen. Si la OA guarda solo ese código, el
  servicio de imagenología no sabe qué se pidió. Es justamente lo que resuelve el catálogo LOINC de este
  proyecto: cada opción del formulario es un examen LOINC distinto, que se asocia a su código Fonasa.
- **El uso de MC aparece una sola vez para toda la OA.** Una misma orden puede pedir «Cerebro sin MC» y
  «Abdomen con MC»: el contraste es un atributo de **cada examen**, no de la orden.
- **La TFG se pide escrita a mano.** Se puede calcular con la creatinina, la edad y el sexo (CKD-EPI 2021).
- **No hay versión ni fecha en los formularios.** Conviene registrar qué versión de la encuesta se respondió,
  por trazabilidad.

---

## 3. Principios de diseño

1. **Un solo punto de entrada:** «Examen imagenológico», disponible en la atención ambulatoria, en el DAU y en
   la hospitalización.
2. **Primero el examen, después el formulario.** El formulario se arma a partir de los exámenes elegidos.
3. **Nunca preguntar lo que se sabe.** Cada dato precargado muestra su fuente y se puede corregir con un clic.
4. **Mostrar solo lo que aplica.** Las secciones aparecen según el examen, el paciente y el contexto.
5. **Los «No» de seguridad son explícitos pero agrupados.** Un solo clic, «Paciente niega todos», deja
   constancia de la declaración. Ninguna respuesta de riesgo viene marcada por defecto.
6. **La pantalla se optimiza; la impresión replica el papel.** La salida impresa o PDF reproduce los formatos
   oficiales con los datos completados (requisito 1.4).

---

## 4. Flujo propuesto

```
[Examen imagenológico]  (ambulatorio, DAU u hospitalización)
        │
        ▼
1. Buscar y elegir examen(es)     ← selector LOINC (texto, figura humana o filtros)
   · define la modalidad → policlínico de destino (una OA por policlínico si hay varios)
   · define con/sin contraste, lateralidad y si aplica tórax alta resolución
        │
        ▼
2. Diagnóstico                    ← precargado con el diagnóstico de la atención en curso
        │
        ▼
3. Panel «Datos de la solicitud»  ← todo precargado: procedencia, motivo, embarazo,
                                     exámenes previos, antecedentes
        │
        ▼
4. Encuesta de MC (solo si algún examen lleva contraste)
   · Nefrotoxicidad: precargada desde la HCE
   · Creatinina/TFG: último resultado y TFG calculada, con alerta si tiene más de 1 mes
   · Reacciones: 3 preguntas + botón «Paciente niega todos»
   · Premedicación: aparece solo si hay alergia o reacción previa, con el esquema según la procedencia
        │
        ▼
5. [Generar OA] → si algún examen lo requiere, se genera el consentimiento prellenado
        │
        ▼
6. Impresión o PDF en el formato oficial: orden + encuesta + consentimiento
```

### Maqueta del paso 4 (encuesta de MC)

```
┌ Encuesta de medio de contraste ─────────────────────────── TC abdomen y pelvis c/MC ┐
│ Factores de nefrotoxicidad (desde la ficha · clic para corregir)                     │
│  ● Mayor de 60 años ............ Sí   (edad 62)                                      │
│  ● Diabetes .................... Sí   (CIE-10 E11 · programa cardiovascular)         │
│  ● Usuario de metformina ....... Sí   (receta activa 12-11-2026)                     │
│  ○ HTA, cardiovascular, renal, mieloma, miastenia, terapia de reemplazo renal ... No │
│                                                                                      │
│ Función renal   Creatinina 0,9 mg/dL · 05-11-2026 (laboratorio) · TFG 68 (CKD-EPI)   │
│                 ✔ vigente (< 1 mes)                                                  │
│ ⚠ Metformina: indicar suspensión y reinicio según protocolo   [Ver indicación]       │
│                                                                                      │
│ Reacciones al MC (preguntar al paciente)                                             │
│  ¿Asma?  Sí / No    ¿Alergia tratada?  Sí / No    ¿Reacción previa a MC?  Sí / No    │
│  [ Paciente niega todos ]                                                            │
│  TC previa con MC: Sí, 14-03-2025 (registro de imagenología)                         │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Reglas de precarga, visualización y obligatoriedad

### 5.1 Datos que completa el sistema

| Campo | Fuente | Clics del usuario |
|---|---|---|
| Datos del paciente, médico solicitante y fecha | Sesión y ficha | 0 |
| Policlínico a derivar | Modalidad del examen elegido | 0 |
| Establecimiento a derivar | Red de la sede: dónde está habilitado el examen (mantenedor de este proyecto) | 0 (1 si hay más de una opción) |
| Con o sin MC | Eje LOINC *Pharmaceutical Substance Given / Route / Timing* del examen | 0 |
| Encuesta tórax alta resolución | Visible si el examen es TC de tórax de alta resolución (403013) | — |
| Lateralidad | Se elige junto con el examen (figura o botón Der/Izq) | Incluida en la selección |
| Procedencia / unidad de origen | DAU → Urgencia (bloqueada); cama ADT → servicio (UPC, MQI, Pabellón…); agenda → Ambulatorio | 0 |
| Datos de hospitalización (sala, cama, aislamiento) | Gestión de camas o ADT | 0 (editable) |
| Motivo de solicitud del examen | Búsqueda SNOMED CT (hallazgo o situación con contexto explícito) o texto libre | 1 búsqueda + 1 clic |
| Motivo del examen | Por defecto «Diagnóstico» | 0 (1 para cambiarlo) |
| Posibilidad de embarazo | Sexo masculino o edad fuera de 10–55 → «No aplica»; embarazo registrado (pregunta del RCE «¿Persona embarazada?») → «Sí» | 0; **1 obligatorio en mujeres de 10 a 55 años sin dato** |
| Exámenes previos | Historial de imagenología del paciente (lista de solo lectura) | 0 |
| Antecedentes (cáncer, tratamiento QMT/RDT, cirugías) | Lista de problemas, oncología, protocolos quirúrgicos | 0 (opcional editar) |
| Nefrotoxicidad: edad > 60 | Fecha de nacimiento | 0 |
| Diabetes, HTA, cardiovascular, renal, mieloma, miastenia | Diagnósticos CIE-10 y programas crónicos (cardiovascular, EMP) | 0 |
| Metformina | Recetas activas | 0 |
| Terapia de reemplazo renal (TRR) | Diagnósticos (Z99.2, N18.5) y programa de diálisis | 0 |
| Creatinina y fecha | Último resultado de laboratorio | 0 (escribir solo si no existe) |
| TFG | Cálculo CKD-EPI 2021 | 0 |
| TC previa con MC | Historial de imagenología | 0 |
| Alergias | Registro de alergias del RCE (contador «Alergias» del menú) | 0 si está registrada |
| Tabaquismo (tórax AR) | Hábitos registrados en la HCE | 0 o 1 |

### 5.2 Visualización condicional

| Sección | Se muestra cuando |
|---|---|
| Encuesta de MC completa | Algún examen seleccionado lleva contraste |
| Bloque de creatinina | Algún factor de nefrotoxicidad es «Sí» (o siempre, si la institución lo prefiere: se precarga igual) |
| «Autorizo MC sin creatinina o con función renal disminuida» | Procedencia Urgencia u Hospitalizado **y** (sin creatinina vigente **o** TFG < 30) |
| Aviso de metformina | Metformina = Sí **y** TFG ≤ 30 (regla del formulario) |
| Premedicación | Alergia tratada = Sí **o** reacción previa = Sí. Se muestra **solo** el esquema que corresponde a la procedencia (ambulatorio / urgencia / alérgico a metilprednisolona) |
| «Paciente en riesgo vital o no aporta datos» | Solo en Urgencia u Hospitalizado. Si se marca, no exige el resto de la encuesta |
| Encuesta tórax alta resolución | Examen 403013 |
| Datos de hospitalización | Unidad de origen Pabellón, MQI o UPC (y sus subunidades) |
| Sección de cesárea del consentimiento | Solo para procedimientos obstétricos (nunca en imagenología) |
| Datos del representante en el consentimiento | Paciente menor de edad o con representante registrado |

### 5.3 Obligatoriedad y validación

- Obligatorios: examen(es), diagnóstico, unidad de origen, embarazo (solo si no se deduce), las 3 preguntas de
  reacción (o «niega todos» o «riesgo vital»), creatinina cuando la exige la regla y TFG < 30 con autorización.
- Opcionales: motivo (tiene valor por defecto), antecedentes y exámenes previos.
- El botón **Generar OA** muestra un contador («Faltan 2») y al pasar el cursor lista lo que falta. Al
  presionarlo con campos pendientes, lleva el foco al primero. Los campos ocultos nunca bloquean (regla 3.4).

---

## 6. Comparación de clics

Caso: TC de abdomen y pelvis con MC, paciente ambulatoria de 62 años, diabética, usuaria de metformina, con
creatinina del mes, sin alergias.

| Paso | Requerimiento tal cual (maqueta imagen 10) | Propuesta |
|---|---|---|
| Abrir OA | +OA (1) | Examen imagenológico (1) |
| Policlínico y establecimiento | 2 listas (4) + Crear (1) | 0 |
| Diagnóstico | Búsqueda + elegir (1) | 0 (precargado) |
| Prestación | Marcar 403020 (1) | Buscar «abdomen pelvis con» + elegir (1) |
| Procedencia, motivo, embarazo | 3 | 0 |
| Uso de MC + abrir encuesta | 2 | 0 |
| 8 factores de nefrotoxicidad | 8 | 0 (verificar) |
| Creatinina, fecha, TFG | 3 campos escritos + calendario (≈3) | 0 |
| Alergias, asma y reacción previa | ≈4 + lista desplegable | **1** («Paciente niega todos») |
| Cerrar encuesta, guardar OA | 2 | Generar OA (1) |
| Imprimir orden + encuesta | 1–2 | 1 |
| Consentimiento (menú lateral → Consentimiento → Hosp. Villarrica → completar datos a mano) | ≈4 + 5 campos escritos | 1 (se genera prellenado) |
| **Total** | **≈ 35 clics + 8 campos escritos** | **6 clics + 1 búsqueda** |

Otros casos:

- **Hombre de 70 años en urgencia, TC de cerebro sin MC:** 3 clics (botón, elegir examen, generar). No se
  muestra encuesta ni embarazo.
- **Paciente con reacción previa a MC:** +2 clics (marcar «Sí» y elegir el tipo). La premedicación aparece ya
  elegida según la procedencia.
- **RX de rodilla derecha desde la UPC:** 3 clics. Sala, cama y unidad vienen del ADT.

---

## 7. Impresión (requisito 1.4)

- La plantilla de impresión replica **exactamente** los formatos oficiales: «Solicitud de Tomografía
  Computada», «Encuesta de Tomografía Computada» y «Consentimiento informado HV», con las casillas marcadas
  según las respuestas.
- Los datos precargados se imprimen igual que los escritos a mano. En el registro electrónico se guarda la
  fuente de cada dato (trazabilidad).
- Con un solo clic se obtiene un PDF con la orden, la encuesta (si corresponde) y el consentimiento (si
  corresponde), en ese orden.
- Se imprimen el número de OA y un código QR para que imagenología recupere la solicitud estructurada.

---

## 8. Cómo se apoya en este proyecto (`refactorizacion-oa`)

- El selector de exámenes (`src/views/Solicitud.vue`, catálogo LOINC desde OCL) ya resuelve la elección del
  examen por modalidad, parte del cuerpo y lateralidad, y los ejes del Radiology Playbook incluyen
  *Rad.Pharmaceutical.Substance Given*, *Rad.Pharmaceutical.Route* y *Rad.Timing*. De ahí se deduce
  «con / sin / sin y con MC» sin preguntarlo.
- El mantenedor (`src/views/Mantenedor.vue`) ya define qué exámenes se pueden pedir por sede y perfil. Hay que
  agregar, por examen:
  - `requiereEncuestaMC` (deducido del LOINC, editable);
  - `requiereConsentimiento` y la plantilla de consentimiento que usa;
  - `encuestaAdicional` (por ejemplo, tórax de alta resolución para 403013);
  - el código Fonasa asociado (relación muchos a uno, que resuelve los códigos repetidos).
- Para el prototipo, la encuesta se puede modelar como un formulario declarativo (preguntas, fuente de
  precarga, regla de visibilidad, regla de obligatoriedad). Así el mismo motor sirve para TC, RX y futuros
  formularios (RM, por ejemplo).

---

## 9. Decisiones que debe tomar el equipo clínico

1. **¿Se acepta «Paciente niega todos» como declaración válida** de las preguntas de reacción, quedando
   registrado quién la hizo y cuándo?
2. **¿Se exige creatinina siempre** que haya contraste, o solo cuando hay algún factor de nefrotoxicidad
   (como dice el papel)?
3. **¿Se acepta deducir «No aplica» en embarazo** para hombres y para mujeres fuera de 10–55 años? ¿Cuál es el
   rango de edad?
4. **¿Qué exámenes de imagenología requieren consentimiento?** (¿Solo con MC? ¿Procedimientos
   intervencionales?)
5. **¿Una OA por examen o una OA por policlínico** cuando se piden varios exámenes a la vez?
6. **Corrección de los códigos repetidos** en los formularios de TC y RX antes de construir la lista.

---

## 10. Prototipo navegable

Está en la app, en la pestaña **«Prototipo OA con encuestas»** (`#/prototipo-oa`, `src/views/PrototipoOA.vue`).
Usa tres pacientes ficticios (`src/data/pacientesDemo.js`): ambulatoria, urgencia (DAU) y hospitalizada en UPC.
Las reglas de precarga, visualización y validación están en `src/utils/reglasOA.js`. Un contador muestra los
clics de la solicitud junto a la estimación para el formulario tal como se pidió. La impresión genera la
orden, las encuestas y el consentimiento en el formato oficial.

Los buscadores SNOMED CT usan el servidor terminológico FHIR (`ValueSet/$expand` con ECL). Si se pide el
equivalente CIE-10, se obtiene con `ConceptMap/$translate` (refset 447562003). Código: `src/utils/terminologia.js`
y `src/components/BuscadorSnomed.vue`. En desarrollo, Vite redirige `/fhir` a `http://localhost:8080` (variable
`FHIR_TARGET`). El prototipo ya no pide el diagnóstico principal: el motivo de solicitud del examen cumple esa función.

La OA con encuestas (`src/components/FormularioOA.vue`) también aparece en la **solicitud con figura humana**
(`#/`), bajo los exámenes elegidos, con un selector de paciente de prueba. El campo obligatorio **«Motivo de
solicitud del examen»** busca en SNOMED CT con la ECL
`<< 404684003 |Hallazgo clínico| OR << 243796009 |Situación con contexto explícito|` y guarda el código. Si no
hay un concepto coincidente, acepta texto libre, que queda marcado como no codificado
(`src/components/BuscadorSnomed.vue`).
