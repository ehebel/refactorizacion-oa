<script setup>
// Prototipo: OA de imagenología con encuesta de medio de contraste, encuesta de TC de tórax
// de alta resolución y consentimiento, con el mínimo de clics (precarga desde el RCE).
import { ref, reactive, computed, watch, nextTick } from 'vue'
import { catalogo, vocabulario } from '../store'
import { LADOS, claseModalidad } from '../data/loinc.js'
import { normalizar, requiereLado } from '../utils/filtros'
import { PACIENTES, PROFESIONAL } from '../data/pacientesDemo'
import BuscadorDiagnostico from '../components/BuscadorDiagnostico.vue'
import { ECL_DIAGNOSTICO } from '../utils/terminologia'
import {
  policlinicoDe, llevaContraste, esToraxAltaResolucion, edadEn, diasDesde, fechaCL, tfgCkdEpi, embarazoDeducido,
  FACTORES_NEFRO, TRR, fuenteFactor, ESQUEMAS, esquemaPremedicacion, UNIDADES, requiereDatosHospitalizacion
} from '../utils/reglasOA'

// ------------------------------------------------------------------ escenario (paciente + contexto)
const pacienteId = ref(PACIENTES[0].id)
const p = computed(() => PACIENTES.find((x) => x.id === pacienteId.value))
const edad = computed(() => edadEn(p.value.paciente.nacimiento))
const esUrgencia = computed(() => p.value.contexto.flujo === 'urgencia')

// ------------------------------------------------------------------ contador de clics
const clics = ref(0)
function contarClic(ev) {
  const el = ev.target.closest('button, input, select, label, a, [data-clic]')
  if (!el || el.closest('[data-no-cuenta]')) return
  // Un clic en un <label> dispara también un clic en su <input>: se cuenta una sola vez
  if (el.tagName === 'INPUT' && el.closest('label') && ev.detail === 0) return
  clics.value++
}

// ------------------------------------------------------------------ 1. exámenes
const nombres = computed(() => vocabulario.value.nombres)
const siglaDe = (examen) => claseModalidad(examen.modalidades[0]).slice(4)
const busqueda = ref('')
const resultados = computed(() => {
  const t = normalizar(busqueda.value.trim())
  if (t.length < 2) return []
  const palabras = t.split(/\s+/)
  // Coincidencias de palabra completa en el nombre primero («con» no debe preferir «sin contraste»)
  const puntaje = (e) => {
    const nombre = normalizar(e.nombre)
    const enNombre = new Set(nombre.split(/[^a-z0-9]+/))
    return (nombre.includes(t) ? 0 : 10) + palabras.filter((w) => !enNombre.has(w)).length
  }
  return catalogo.value.examenes
    .filter((e) => {
      const texto = normalizar(`${e.nombre} ${e.buscable ?? ''}`)
      return palabras.every((w) => texto.includes(w))
    })
    .map((e) => [puntaje(e), e])
    .sort((a, b) => a[0] - b[0])
    .slice(0, 8)
    .map(([, e]) => e)
})
const seleccion = ref([])
const generado = ref(null) // OA generadas (paso final)
let uid = 0
const entrada = ref(null)
function agregar(examen) {
  const sigla = siglaDe(examen)
  seleccion.value.push({
    uid: ++uid,
    examen,
    sigla,
    pideLado: requiereLado(examen),
    lado: null,
    conMC: llevaContraste(examen, sigla, vocabulario.value),
    altaRes: sigla === 'TC' && esToraxAltaResolucion(examen)
  })
  busqueda.value = ''
  generado.value = null
  nextTick(() => entrada.value?.focus())
}
const quitar = (u) => (seleccion.value = seleccion.value.filter((s) => s.uid !== u))
const conMC = computed(() => seleccion.value.some((s) => s.conMC))
const altaRes = computed(() => seleccion.value.some((s) => s.altaRes))
const policlinicos = computed(() => [...new Set(seleccion.value.map((s) => policlinicoDe(s.sigla)))])

// ------------------------------------------------------------------ formulario precargado
const f = reactive({})
const fuente = reactive({}) // campo → de dónde salió el valor precargado
function precargar() {
  const x = p.value
  const ctx = x.contexto
  for (const k of Object.keys(fuente)) delete fuente[k]
  Object.assign(f, {
    procedencia: ctx.unidad,
    subunidad: ctx.subunidad ?? null,
    hosp: { sala: ctx.cama?.sala ?? '', cama: ctx.cama?.cama ?? '', aislamiento: ctx.cama?.aislamiento ?? '', anexo: ctx.cama?.anexo ?? '' },
    diagnostico: { codigo: x.diagnosticoAtencion.snomed, display: x.diagnosticoAtencion.display, cie10: x.diagnosticoAtencion.cie10 },
    motivo: 'Diagnóstico',
    embarazo: embarazoDeducido(x)?.valor ?? null,
    antecedentes: { ...x.antecedentes },
    ar: {
      tabaquismo: x.habitos.tabaquismo ? (x.habitos.tabaquismo.fuma ? 'si' : 'no') : null,
      cantidad: x.habitos.tabaquismo?.detalle ?? '',
      reumato: '',
      farmaco: '',
      laboral: ''
    },
    factores: Object.fromEntries(FACTORES_NEFRO.map((fa) => [fa.id, !!fa.buscar(x)])),
    trr: Object.fromEntries(TRR.map((t) => [t.id, !!t.buscar(x)])),
    creatinina: x.laboratorio.creatinina?.valor ?? null,
    creatFecha: x.laboratorio.creatinina?.fecha ?? '',
    autoriza: false,
    asma: x.diagnosticos.some((d) => /^J45/.test(d.codigo)) ? true : null,
    alergia: x.alergias.some((a) => a.tratada) ? true : null,
    reaccion: x.alergias.some((a) => /contraste/i.test(a.agente)) ? true : null,
    tipoReaccion: x.alergias.find((a) => /contraste/i.test(a.agente))?.reaccion ?? '',
    riesgoVital: false,
    niegaTodos: false
  })
  fuente.procedencia = ctx.origen
  fuente.diagnostico = 'Diagnóstico de la atención en curso'
  if (f.embarazo) fuente.embarazo = embarazoDeducido(x).fuente
  if (ctx.cama) fuente.hosp = 'Gestión de camas'
  if (f.ar.tabaquismo) fuente.tabaquismo = 'Hábitos registrados en la HCE'
  if (f.creatinina) fuente.creatinina = 'Último resultado de laboratorio'
  if (f.asma) fuente.asma = 'CIE-10 J45 · lista de problemas'
  if (f.alergia) fuente.alergia = `Alergias RCE: ${x.alergias.map((a) => a.agente).join(', ')}`
  if (f.reaccion) fuente.reaccion = `Alergias RCE: ${f.tipoReaccion}`
}
watch(pacienteId, () => {
  precargar()
  seleccion.value = []
  generado.value = null
  clics.value = 0
}, { immediate: true })

// Exámenes previos y TC previa con MC (historial de imagenología)
const tcPreviaMC = computed(() => p.value.imagenesPrevias.find((i) => i.contraste))

// ------------------------------------------------------------------ reglas de la encuesta de MC
const algunFactor = computed(() => Object.values(f.factores).some(Boolean) || Object.values(f.trr).some(Boolean))
const creatVigente = computed(() => !!f.creatinina && !!f.creatFecha && diasDesde(f.creatFecha) <= 30)
const tfg = computed(() => (f.creatinina ? tfgCkdEpi(Number(f.creatinina), edad.value, p.value.paciente.sexo) : null))
const ambulatorio = computed(() => f.procedencia === 'AMBULATORIO')
const muestraAutoriza = computed(
  () => conMC.value && ((tfg.value !== null && tfg.value < 30) || (!ambulatorio.value && algunFactor.value && !creatVigente.value))
)
const avisoMetformina = computed(() => f.factores.metformina && tfg.value !== null && tfg.value <= 30)
const muestraPremed = computed(() => f.alergia === true || f.reaccion === true)
const esquema = computed(() => esquemaPremedicacion(p.value, f.procedencia))
function niegaTodos() {
  for (const k of ['asma', 'alergia', 'reaccion']) if (f[k] === null) f[k] = false
  f.niegaTodos = true
}
const reaccionesPendientes = computed(() => ['asma', 'alergia', 'reaccion'].filter((k) => f[k] === null).length)

// Datos de hospitalización (ítem 3 de la OA de RX)
const muestraHosp = computed(() => requiereDatosHospitalizacion(f.procedencia))

// ------------------------------------------------------------------ validación
const pendientes = computed(() => {
  const l = []
  if (!seleccion.value.length) l.push({ id: 'examenes', texto: 'Elegir al menos un examen' })
  for (const s of seleccion.value) if (s.pideLado && !s.lado) l.push({ id: 'examenes', texto: `Indicar el lado de «${s.examen.nombre}»` })
  if (!f.diagnostico?.codigo) l.push({ id: 'datos', texto: 'Diagnóstico principal' })
  if (!f.procedencia) l.push({ id: 'datos', texto: 'Unidad de origen' })
  if (muestraHosp.value && (!f.hosp.sala || !f.hosp.cama)) l.push({ id: 'datos', texto: 'Sala y cama (datos de hospitalización)' })
  if (!f.embarazo) l.push({ id: 'datos', texto: 'Posibilidad de embarazo' })
  if (conMC.value && !f.riesgoVital) {
    if (reaccionesPendientes.value) l.push({ id: 'mc', texto: 'Preguntas de reacción al medio de contraste' })
    if (f.reaccion && !f.tipoReaccion.trim()) l.push({ id: 'mc', texto: '¿Cuál fue la reacción previa al MC?' })
    if (algunFactor.value && !creatVigente.value && !(f.autoriza && !ambulatorio.value))
      l.push({ id: 'mc', texto: ambulatorio.value ? 'Creatinina vigente (máximo 1 mes en ambulatorios)' : 'Creatinina vigente o autorización sin creatinina' })
    if (tfg.value !== null && tfg.value < 30 && !f.autoriza) l.push({ id: 'mc', texto: 'Autorizar el MC con TFG < 30' })
  }
  return l
})
const verPendientes = ref(false)
function irA(id) {
  document.getElementById(`sec-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// Clics que exigiría el formulario tal como se pidió (maqueta del documento), para comparar
const clicsOriginal = computed(() => {
  if (!seleccion.value.length) return null
  let n = 1 + 5 + 1 + seleccion.value.length + 3 + 2 // +OA, policlínico/establecimiento/crear, diagnóstico, prestaciones, procedencia/motivo/embarazo, guardar/imprimir
  if (muestraHosp.value) n += 4
  if (altaRes.value) n += 6
  if (conMC.value) n += 2 + 8 + 3 + 5 + 1 + 4 // MC + abrir, nefro, calendario de creatinina, reacciones, cerrar, consentimiento (además de ~8 campos escritos)
  return n
})

// ------------------------------------------------------------------ generar OA, consentimiento e impresión
function generar() {
  if (pendientes.value.length) {
    verPendientes.value = true
    irA(pendientes.value[0].id)
    return
  }
  const ahora = new Date()
  generado.value = {
    fecha: ahora.toLocaleDateString('es-CL'),
    hora: ahora.toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' }),
    ordenes: policlinicos.value.map((pol, i) => ({
      numero: `OA-${String(212894603 + i)}`,
      policlinico: pol,
      examenes: seleccion.value.filter((s) => policlinicoDe(s.sigla) === pol)
    })),
    consentimiento: conMC.value
  }
  verPendientes.value = false
}
async function imprimir() {
  await nextTick()
  window.print()
}
const ladoTexto = (s) => (s.lado ? ` (${nombres.value[s.lado] ?? s.lado})` : '')
const sn = (v) => (v === true ? 'Sí' : v === false ? 'No' : '—')
const unidadTexto = computed(() => {
  const u = UNIDADES.find((x) => x.id === f.procedencia)
  return u ? u.texto + (f.subunidad ? ` · ${f.subunidad}` : '') : ''
})
</script>

<template>
  <header class="barra">
    <div>
      <h1>Prototipo · Orden de atención de imagenología con encuestas</h1>
      <p>Elija un paciente de prueba, busque el examen y observe qué completa el sistema. Los datos son ficticios.</p>
    </div>
    <div class="contador-clics" data-no-cuenta aria-live="polite">
      <span class="num">{{ clics }}</span>
      <span>clics en esta solicitud</span>
      <small v-if="clicsOriginal">Formulario tal como se pidió: ≈ {{ clicsOriginal }} clics</small>
    </div>
  </header>

  <div class="escenarios" data-no-cuenta role="radiogroup" aria-label="Paciente de prueba">
    <button
      v-for="x in PACIENTES" :key="x.id" role="radio" :aria-checked="pacienteId === x.id"
      class="escenario" :class="{ on: pacienteId === x.id }" @click="pacienteId = x.id"
    >
      <strong>{{ x.escenario }}</strong>
      <span>{{ x.resumen }}</span>
    </button>
  </div>

  <main class="oa" @click="contarClic">
    <!-- Cabecera de la OA: todo desde la sesión y la ficha -->
    <section class="card paciente">
      <div><small>Paciente</small><strong>{{ p.paciente.nombre }}</strong><span>RUN {{ p.paciente.run }} · {{ edad }} años · {{ p.paciente.sexo === 'F' ? 'Mujer' : 'Hombre' }} · {{ p.paciente.prevision }}</span></div>
      <div><small>Profesional</small><strong>{{ PROFESIONAL.nombre }}</strong><span>{{ PROFESIONAL.especialidad }}</span></div>
      <div><small>Se abre desde</small><strong>{{ p.contexto.origen }}</strong><span>Botón «Examen imagenológico»</span></div>
      <div><small>Policlínico a derivar</small><strong>{{ policlinicos.join(' + ') || '— según el examen —' }}</strong>
        <span v-if="policlinicos.length > 1">Se generarán {{ policlinicos.length }} OA, una por policlínico</span>
        <span v-else>Se deduce de la modalidad del examen</span></div>
    </section>

    <!-- 1. Exámenes -->
    <section id="sec-examenes" class="card">
      <h2><span class="paso">1</span> Prestación solicitada</h2>
      <div class="buscador">
        <input
          ref="entrada" v-model="busqueda" type="search" placeholder="Escriba el examen, por ejemplo «tc abdomen», «torax alta», «rodilla»…"
          aria-label="Buscar examen" @keydown.enter.prevent="resultados[0] && agregar(resultados[0])"
        />
        <ul v-if="resultados.length" class="resultados">
          <li v-for="e in resultados" :key="e.id">
            <button @click="agregar(e)">
              <span class="badge" :class="claseModalidad(e.modalidades[0])">{{ siglaDe(e) }}</span>
              <span>{{ e.nombre }}</span>
              <span v-if="llevaContraste(e, siglaDe(e), vocabulario)" class="tag mc">Con MC</span>
            </button>
          </li>
        </ul>
        <p v-else-if="busqueda.trim().length >= 2" class="suave">Sin resultados.</p>
      </div>
      <ul v-if="seleccion.length" class="elegidos">
        <li v-for="s in seleccion" :key="s.uid" :class="{ falta: s.pideLado && !s.lado }">
          <span class="badge" :class="claseModalidad(s.examen.modalidades[0])">{{ s.sigla }}</span>
          <div class="info">
            <strong>{{ s.examen.nombre }}</strong>
            <small>{{ s.examen.codigo }}<template v-if="s.examen.loinc"> · LOINC {{ s.examen.loinc }}</template></small>
            <span class="tags">
              <span v-if="s.conMC" class="tag mc" title="Deducido del examen: no se pregunta">Con medio de contraste → encuesta de MC</span>
              <span v-else-if="s.sigla === 'TC'" class="tag">Sin medio de contraste</span>
              <span v-if="s.altaRes" class="tag ar">Encuesta TC de tórax de alta resolución</span>
            </span>
          </div>
          <div v-if="s.pideLado" class="lados" role="radiogroup" :aria-label="`Lado de ${s.examen.nombre}`">
            <button v-for="l in LADOS" :key="l" role="radio" :aria-checked="s.lado === l" :class="{ on: s.lado === l }" @click="s.lado = l">
              {{ nombres[l] ?? l }}
            </button>
          </div>
          <button class="quitar" title="Quitar" @click="quitar(s.uid)">×</button>
        </li>
      </ul>
    </section>

    <template v-if="seleccion.length">
      <!-- 2. Datos de la solicitud (precargados) -->
      <section id="sec-datos" class="card">
        <h2><span class="paso">2</span> Datos de la solicitud <small>precargados · revise y corrija solo si es necesario</small></h2>
        <div class="grilla">
          <div class="campo ancho">
            <label for="diag">Diagnóstico principal</label>
            <BuscadorDiagnostico id="diag" v-model="f.diagnostico" />
            <span class="fuente">{{ f.diagnostico?.codigo === p.diagnosticoAtencion.snomed ? fuente.diagnostico : 'Elegido por el profesional' }} · SNOMED CT, ECL {{ ECL_DIAGNOSTICO }}</span>
          </div>

          <div class="campo ancho">
            <span class="etq">Unidad de origen</span>
            <div class="seg">
              <button
                v-for="u in UNIDADES" :key="u.id" :class="{ on: f.procedencia === u.id }"
                :disabled="esUrgencia ? u.id !== 'URGENCIA' : u.id === 'URGENCIA'"
                :title="u.id === 'URGENCIA' && !esUrgencia ? 'Solo se asigna automáticamente desde el DAU' : ''"
                @click="f.procedencia = u.id; f.subunidad = u.sub?.[0] ?? null"
              >{{ u.texto }}</button>
            </div>
            <div v-if="UNIDADES.find((u) => u.id === f.procedencia)?.sub" class="seg sub">
              <button v-for="su in UNIDADES.find((u) => u.id === f.procedencia).sub" :key="su" :class="{ on: f.subunidad === su }" @click="f.subunidad = su">{{ su }}</button>
            </div>
            <span class="fuente">{{ fuente.procedencia }}<template v-if="esUrgencia"> · bloqueada: OA generada desde el DAU</template></span>
          </div>

          <div v-if="muestraHosp" class="campo ancho hosp">
            <span class="etq">Datos de hospitalización</span>
            <div class="fila">
              <label>Sala <input v-model="f.hosp.sala" /></label>
              <label>Cama <input v-model="f.hosp.cama" /></label>
              <label>Aislamiento <input v-model="f.hosp.aislamiento" placeholder="No" /></label>
              <label>Anexo <input v-model="f.hosp.anexo" /></label>
            </div>
            <span class="fuente">{{ fuente.hosp ?? 'Complete sala y cama' }}</span>
          </div>

          <div class="campo">
            <span class="etq">Motivo del examen</span>
            <div class="seg">
              <button v-for="m in ['Diagnóstico', 'Tratamiento', 'Seguimiento', 'Control']" :key="m" :class="{ on: f.motivo === m }" @click="f.motivo = m">{{ m }}</button>
            </div>
            <span class="fuente">Por defecto: Diagnóstico</span>
          </div>

          <div class="campo" :class="{ pide: !f.embarazo }">
            <span class="etq">Posibilidad de embarazo</span>
            <div class="seg">
              <button v-for="[v, t] in [['si', 'Sí'], ['no', 'No'], ['noaplica', 'No aplica']]" :key="v" :class="{ on: f.embarazo === v }" @click="f.embarazo = v">{{ t }}</button>
            </div>
            <span class="fuente">{{ fuente.embarazo ?? `Mujer de ${edad} años: debe preguntarse` }}</span>
          </div>

          <div class="campo">
            <span class="etq">Exámenes previos</span>
            <ul v-if="p.imagenesPrevias.length" class="previos">
              <li v-for="i in p.imagenesPrevias" :key="i.fecha">{{ fechaCL(i.fecha) }} · {{ i.examen }}</li>
            </ul>
            <span v-else class="suave">Sin exámenes de imagenología registrados</span>
            <span class="fuente">Historial de imagenología</span>
          </div>

          <div class="campo">
            <span class="etq">Antecedentes</span>
            <div class="fila cols">
              <label>Cáncer <input v-model="f.antecedentes.cancer" placeholder="—" /></label>
              <label>Tratamiento <input v-model="f.antecedentes.tratamiento" placeholder="—" /></label>
              <label>Cirugías <input v-model="f.antecedentes.cirugias" placeholder="—" /></label>
            </div>
            <span class="fuente">Lista de problemas y protocolos quirúrgicos · opcional</span>
          </div>
        </div>
      </section>

      <!-- 3. Encuesta TC de tórax de alta resolución -->
      <section v-if="altaRes" id="sec-ar" class="card">
        <h2><span class="paso">3</span> Encuesta TC de tórax de alta resolución <small>solo porque se eligió TC de tórax de alta resolución (403013)</small></h2>
        <div class="grilla">
          <div class="campo">
            <span class="etq">Tabaquismo</span>
            <div class="seg">
              <button :class="{ on: f.ar.tabaquismo === 'si' }" @click="f.ar.tabaquismo = 'si'">Sí</button>
              <button :class="{ on: f.ar.tabaquismo === 'no' }" @click="f.ar.tabaquismo = 'no'">No</button>
            </div>
            <span class="fuente">{{ fuente.tabaquismo ?? 'Sin registro · opcional' }}</span>
          </div>
          <div v-if="f.ar.tabaquismo === 'si'" class="campo"><label>Cantidad diaria / ¿hace cuánto fuma?</label><input v-model="f.ar.cantidad" /></div>
          <div class="campo"><label>Enfermedad reumatológica</label><input v-model="f.ar.reumato" placeholder="Opcional" /></div>
          <div class="campo"><label>Tratamiento farmacológico</label><input v-model="f.ar.farmaco" placeholder="Opcional" /></div>
          <div class="campo"><label>Exposición laboral</label><input v-model="f.ar.laboral" placeholder="Opcional" /></div>
        </div>
      </section>

      <!-- 4. Encuesta de medio de contraste -->
      <section v-if="conMC" id="sec-mc" class="card mc-card">
        <h2><span class="paso">{{ altaRes ? 4 : 3 }}</span> Encuesta de medio de contraste <small>se activó sola porque un examen lleva contraste</small></h2>

        <label v-if="!ambulatorio" class="riesgo">
          <input v-model="f.riesgoVital" type="checkbox" />
          Paciente en riesgo vital o no aporta datos debido a su condición clínica, y no está acompañado de familiares que puedan informar
        </label>

        <template v-if="!f.riesgoVital">
          <h3>Factores de riesgo de nefrotoxicidad <small>desde la ficha · clic para corregir</small></h3>
          <div class="factores">
            <button
              v-for="fa in FACTORES_NEFRO" :key="fa.id" class="factor" :class="{ si: f.factores[fa.id] }"
              :aria-pressed="f.factores[fa.id]" @click="f.factores[fa.id] = !f.factores[fa.id]"
            >
              <span class="valor">{{ f.factores[fa.id] ? 'Sí' : 'No' }}</span>
              <span class="txt">{{ fa.texto }}</span>
              <small>{{ fa.id === 'mayor60' ? `Edad ${edad} años` : fuenteFactor(fa.buscar(p)) }}</small>
            </button>
          </div>
          <div class="trr">
            <span class="etq">Terapia de reemplazo renal:</span>
            <label v-for="t in TRR" :key="t.id"><input v-model="f.trr[t.id]" type="checkbox" /> {{ t.texto }}</label>
          </div>

          <div class="renal" :class="{ alerta: algunFactor && !creatVigente, critico: tfg !== null && tfg < 30 }">
            <div class="fila">
              <label>Creatinina (mg/dL) <input v-model.number="f.creatinina" type="number" step="0.1" min="0" /></label>
              <label>Fecha <input v-model="f.creatFecha" type="date" /></label>
              <div class="tfg"><small>TFG (CKD-EPI 2021)</small><strong>{{ tfg ?? '—' }}</strong><small>mL/min/1,73 m²</small></div>
            </div>
            <span class="fuente">
              <template v-if="fuente.creatinina && f.creatinina">{{ fuente.creatinina }} · hace {{ diasDesde(f.creatFecha) }} {{ diasDesde(f.creatFecha) === 1 ? 'día' : 'días' }}</template>
              <template v-else>Sin creatinina en el laboratorio</template>
              <template v-if="algunFactor"> · requerida porque hay factores de riesgo<template v-if="ambulatorio"> (máximo 1 mes en ambulatorios)</template></template>
              <template v-else> · no requerida: sin factores de riesgo</template>
            </span>
            <p v-if="algunFactor && f.creatinina && !creatVigente" class="msj">La creatinina tiene más de 1 mes.</p>
          </div>

          <label v-if="muestraAutoriza" class="autoriza">
            <input v-model="f.autoriza" type="checkbox" />
            <span v-if="tfg !== null && tfg < 30">TFG &lt; 30: autorizo la administración de MC previa hidratación del paciente.</span>
            <span v-else>Autorizo el uso de MC sin evaluación de creatininemia debido a la condición clínica del paciente.</span>
          </label>

          <p v-if="avisoMetformina" class="metformina">
            <strong>Metformina:</strong> con TFG ≤ 30, indicar la suspensión y el reinicio del tratamiento cuando se administre el MC.
          </p>

          <h3>Factores de riesgo de reacción al medio de contraste <small>preguntar al paciente</small></h3>
          <div class="reacciones">
            <div v-for="[k, t, fu] in [['asma', '¿El paciente es asmático?', 'asma'], ['alergia', '¿Tiene alguna alergia tratada con medicamentos?', 'alergia'], ['reaccion', '¿Ha tenido reacciones previas al MC?', 'reaccion']]" :key="k" class="preg" :class="{ pide: f[k] === null }">
              <span>{{ t }}</span>
              <div class="seg">
                <button :class="{ on: f[k] === true }" @click="f[k] = true">Sí</button>
                <button :class="{ on: f[k] === false }" @click="f[k] = false">No</button>
              </div>
              <small class="fuente">{{ fuente[fu] ?? (f[k] === false && f.niegaTodos ? 'Paciente niega' : '') }}</small>
            </div>
            <input v-if="f.reaccion" v-model="f.tipoReaccion" class="cual" placeholder="¿Cuál fue la reacción?" aria-label="Reacción previa al MC" />
            <button v-if="reaccionesPendientes" class="btn niega" @click="niegaTodos">
              Paciente niega {{ reaccionesPendientes === 3 ? 'todos' : 'los restantes' }}
            </button>
            <p v-if="f.asma" class="nota">Indicar al paciente que traiga su inhalador el día del examen.</p>
            <p class="nota suave">
              TC previa con MC:
              <template v-if="tcPreviaMC">Sí, {{ fechaCL(tcPreviaMC.fecha) }} ({{ tcPreviaMC.examen }})</template>
              <template v-else>No se ha realizado TC con MC antes</template>
              · historial de imagenología
            </p>
          </div>

          <div v-if="muestraPremed" class="premed">
            <h3>Premedicación indicada</h3>
            <p><strong>{{ ESQUEMAS[esquema].titulo }}:</strong> {{ ESQUEMAS[esquema].texto }}</p>
            <small>Esquema elegido según la unidad de origen ({{ unidadTexto }}). Ajustar dosis en pacientes pediátricos.</small>
          </div>
        </template>
      </section>

      <!-- Pie: validación y generación -->
      <section class="card pie">
        <div class="estado">
          <template v-if="pendientes.length">
            <strong class="faltan">Faltan {{ pendientes.length }}</strong>
            <button class="link" @click="verPendientes = !verPendientes">{{ verPendientes ? 'ocultar' : 'ver qué falta' }}</button>
          </template>
          <strong v-else class="listo">Todo listo para generar</strong>
          <ul v-if="verPendientes && pendientes.length" class="lista-pend">
            <li v-for="(x, i) in pendientes" :key="i"><button class="link" @click="irA(x.id)">{{ x.texto }}</button></li>
          </ul>
        </div>
        <button class="btn grande" :class="{ deshab: pendientes.length }" @click="generar">
          Generar OA<template v-if="conMC"> + encuesta + consentimiento</template>
        </button>
      </section>

      <section v-if="generado" class="card resultado">
        <h2>Listo</h2>
        <ul>
          <li v-for="o in generado.ordenes" :key="o.numero"><strong>{{ o.numero }}</strong> · {{ o.policlinico }} · {{ o.examenes.length }} examen(es)</li>
          <li v-if="conMC">Encuesta de medio de contraste adjunta</li>
          <li v-if="altaRes">Encuesta de TC de tórax de alta resolución adjunta</li>
          <li v-if="generado.consentimiento">Consentimiento informado Hospital Villarrica prellenado (faltan solo las firmas), asociado a {{ generado.ordenes.map((o) => o.numero).join(', ') }}</li>
        </ul>
        <button class="btn" @click="imprimir">Imprimir en formato oficial</button>
        <p class="suave">Total: <strong>{{ clics }}</strong> clics<template v-if="clicsOriginal"> (≈ {{ clicsOriginal }} con el formulario tal como se pidió)</template>.</p>
      </section>
    </template>
  </main>

  <!-- ================= Impresión: replica los formatos oficiales ================= -->
  <section v-if="generado" class="impresion hoja" aria-hidden="true">
    <article v-for="o in generado.ordenes" :key="o.numero" class="pagina">
      <header class="membrete"><div class="logo">Servicio de Salud<br />Araucanía Sur</div>
        <h1>SOLICITUD DE<br /><b>{{ o.policlinico }}</b></h1><div class="nro">{{ o.numero }}<br />Fecha {{ generado.fecha }}</div></header>
      <h4>Datos del paciente</h4>
      <table class="t"><tbody><tr><td>Nombre<b>{{ p.paciente.nombre }}</b></td><td>RUT<b>{{ p.paciente.run }}</b></td><td>Fecha de nacimiento<b>{{ fechaCL(p.paciente.nacimiento) }}</b></td><td>Edad<b>{{ edad }}</b></td></tr>
        <tr><td>Teléfono<b>{{ p.paciente.telefono }}</b></td><td>Previsión<b>{{ p.paciente.prevision }}</b></td><td>Ficha<b>{{ p.paciente.ficha }}</b></td><td>Hospital<b>Villarrica</b></td></tr></tbody></table>
      <h4>Procedencia</h4>
      <p class="chk"><span v-for="u in UNIDADES" :key="u.id">{{ f.procedencia === u.id ? '☒' : '☐' }} {{ u.texto }}</span>
        <template v-if="muestraHosp"> · {{ f.subunidad }} · {{ f.hosp.sala }} / cama {{ f.hosp.cama }} · Aislamiento: {{ f.hosp.aislamiento || 'No' }}</template></p>
      <h4>Prestación solicitada</h4>
      <ul class="prest"><li v-for="s in o.examenes" :key="s.uid">☒ {{ s.examen.codigo }} {{ s.examen.nombre }}{{ ladoTexto(s) }}<template v-if="s.examen.loinc"> · LOINC {{ s.examen.loinc }}</template></li></ul>
      <p v-if="o.examenes.some((s) => s.sigla === 'TC')" class="chk">Uso de medio de contraste: {{ o.examenes.some((s) => s.conMC) ? '☐ sin MC ☒ con MC (ver encuesta)' : '☒ sin MC ☐ con MC' }}</p>
      <template v-if="o.examenes.some((s) => s.altaRes)">
        <h4>Encuesta TC de tórax de alta resolución</h4>
        <table class="t"><tbody><tr><td>Tabaquismo<b>{{ f.ar.tabaquismo === 'si' ? 'Sí' : f.ar.tabaquismo === 'no' ? 'No' : '—' }}</b></td><td>Cantidad / desde cuándo<b>{{ f.ar.cantidad || '—' }}</b></td></tr>
          <tr><td>Enfermedad reumatológica<b>{{ f.ar.reumato || '—' }}</b></td><td>Tratamiento farmacológico<b>{{ f.ar.farmaco || '—' }}</b></td></tr><tr><td colspan="2">Exposición laboral<b>{{ f.ar.laboral || '—' }}</b></td></tr></tbody></table>
      </template>
      <h4>Diagnóstico y antecedentes clínicos</h4>
      <p class="caja">{{ f.diagnostico.display }} · SNOMED CT {{ f.diagnostico.codigo }}<template v-if="f.diagnostico.cie10"> · CIE-10 {{ f.diagnostico.cie10 }}</template></p>
      <table class="t"><tbody><tr><td>Motivo del examen<b>{{ f.motivo }}</b></td><td>Posibilidad de embarazo<b>{{ { si: 'Sí', no: 'No', noaplica: 'No aplica' }[f.embarazo] }}</b></td></tr>
        <tr><td>Exámenes previos<b>{{ p.imagenesPrevias.map((i) => i.examen).join('; ') || '—' }}</b></td><td>Cáncer / tratamiento / cirugías<b>{{ [f.antecedentes.cancer, f.antecedentes.tratamiento, f.antecedentes.cirugias].filter(Boolean).join(' · ') || '—' }}</b></td></tr></tbody></table>
      <div class="firma"><span>{{ PROFESIONAL.nombre }} · RUT {{ PROFESIONAL.run }}<br />Médico solicitante</span></div>
    </article>

    <article v-if="conMC" class="pagina">
      <header class="membrete"><div class="logo">Servicio de Salud<br />Araucanía Sur</div><h1>ENCUESTA DE<br /><b>TOMOGRAFÍA COMPUTADA</b></h1><div class="nro">Fecha {{ generado.fecha }}</div></header>
      <table class="t"><tbody><tr><td>Nombre<b>{{ p.paciente.nombre }}</b></td><td>RUT<b>{{ p.paciente.run }}</b></td></tr></tbody></table>
      <template v-if="f.riesgoVital"><p class="caja">☒ Paciente en riesgo vital o no aporta datos debido a su condición clínica, y no se encuentra acompañado de familiares que puedan proporcionar información.</p></template>
      <template v-else>
        <h4>Factores de riesgo relacionados con nefrotoxicidad</h4>
        <table class="t f2"><tbody><tr v-for="i in [0, 2, 4, 6]" :key="i">
          <td v-for="fa in FACTORES_NEFRO.slice(i, i + 2)" :key="fa.id">{{ fa.texto }} <b class="inl">{{ f.factores[fa.id] ? '☒ Sí ☐ No' : '☐ Sí ☒ No' }}</b></td></tr></tbody></table>
        <p class="chk"><span v-for="t in TRR" :key="t.id">{{ f.trr[t.id] ? '☒' : '☐' }} {{ t.texto }}</span></p>
        <table class="t"><tbody><tr><td>Creatinina<b>{{ f.creatinina ?? '—' }}</b></td><td>Fecha<b>{{ fechaCL(f.creatFecha) || '—' }}</b></td><td>TFG<b>{{ tfg ?? '—' }}</b></td></tr></tbody></table>
        <p class="chk">{{ f.autoriza ? '☒' : '☐' }} Autorizo el uso de MC sin evaluación de creatininemia y/o con función renal disminuida debido a la condición clínica del paciente.</p>
        <h4>Factores de riesgo que pueden generar reacciones al medio de contraste</h4>
        <ol class="preguntas">
          <li>¿El paciente es asmático? <b>{{ sn(f.asma) }}</b></li>
          <li>¿Posee algún tipo de alergia tratada con medicamentos? <b>{{ sn(f.alergia) }}</b></li>
          <li>¿Ha tenido reacciones previas asociadas al uso de MC? <b>{{ sn(f.reaccion) }}</b> {{ f.reaccion ? f.tipoReaccion : '' }}</li>
          <li>{{ tcPreviaMC ? '☐' : '☒' }} No se ha realizado TC con MC antes</li>
        </ol>
        <template v-if="muestraPremed"><h4>Premedicación</h4><p class="caja"><b>{{ ESQUEMAS[esquema].titulo }}:</b> {{ ESQUEMAS[esquema].texto }}</p></template>
      </template>
      <div class="firma"><span>{{ PROFESIONAL.nombre }} · RUT {{ PROFESIONAL.run }}<br />Médico solicitante</span></div>
    </article>

    <article v-if="generado.consentimiento" class="pagina">
      <header class="membrete"><div class="logo">Servicio de Salud<br />Araucanía Sur</div><h1><b>CONSENTIMIENTO INFORMADO</b></h1><div class="nro">Hospital Villarrica</div></header>
      <p>En Villarrica, a {{ generado.fecha }}.</p>
      <p>Entre el paciente <b>{{ p.paciente.nombre }}</b>, RUN <b>{{ p.paciente.run }}</b>, y/o su representante ………………………… RUN ……………, y el médico que suscribe, se ha convenido en dejar constancia de los siguientes hechos:</p>
      <ol class="cons">
        <li>El paciente y/o su representante declara(n) por este acto haber recibido oportuna y completa información sobre los objetivos y características del o los procedimiento(s) que se le realizarán al paciente, los riesgos que pueden representar y las alternativas de tratamiento disponibles.</li>
        <li>Asimismo, declara(n) haber comprendido la información proporcionada y que ha(n) entendido también las explicaciones a las preguntas formuladas, las que han sido aclaradas a entera satisfacción.</li>
        <li>Después de lo anteriormente expuesto, el paciente y/o su representante manifiestan su consentimiento en forma libre y debidamente informado para que el paciente sea sometido a:</li>
      </ol>
      <p class="caja">Procedimiento: <b>{{ seleccion.filter((s) => s.conMC).map((s) => s.examen.nombre + ladoTexto(s)).join('; ') }}, con administración de medio de contraste</b> · {{ generado.ordenes.map((o) => o.numero).join(', ') }}</p>
      <p>Y a las acciones que el equipo médico considere necesarias en el caso de surgir situaciones no esperadas o complicaciones.</p>
      <table class="t firmas"><tbody><tr><th>Nombre, RUN y firma del médico</th><th>Firma del paciente</th><th>Firma del representante</th></tr>
        <tr><td>{{ PROFESIONAL.nombre }}<br />{{ PROFESIONAL.run }}</td><td></td><td></td></tr></tbody></table>
      <h4>Rechazo o revocación del consentimiento</h4>
      <p>Yo, ……………………………………… RUN ……………… (si es familiar, detalle el parentesco y el nombre del paciente) …………………………, después de ser informado/a de la naturaleza y riesgos del procedimiento propuesto, manifiesto de forma libre mi negación/revocación para su realización, haciéndome responsable de las consecuencias que puedan derivar de esta decisión.</p>
      <div class="firma"><span>Firma paciente o representante legal</span></div>
    </article>
  </section>
</template>

<style scoped>
.barra { padding: 20px 28px 8px; display: flex; gap: 16px; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; }
.barra h1 { margin: 0; font-size: 1.35rem; }
.barra p { margin: 4px 0 0; color: var(--texto-suave); font-size: .9rem; }
.contador-clics { display: grid; justify-items: end; gap: 2px; background: var(--superficie); border: 1px solid var(--borde); border-radius: 12px; padding: 8px 14px; }
.contador-clics .num { font-size: 1.8rem; font-weight: 800; color: var(--primario); line-height: 1; }
.contador-clics span { font-size: .78rem; color: var(--texto-suave); }
.contador-clics small { font-size: .74rem; color: #b35f00; }

.escenarios { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px; padding: 8px 28px; }
.escenario { text-align: left; display: grid; gap: 3px; padding: 10px 14px; border-radius: 12px; border: 1.5px solid var(--borde); background: var(--superficie); cursor: pointer; }
.escenario strong { font-size: .88rem; }
.escenario span { font-size: .78rem; color: var(--texto-suave); }
.escenario.on { border-color: var(--primario); background: var(--primario-suave); }

.oa { display: grid; gap: 14px; padding: 8px 28px 40px; max-width: 1100px; }
h2 { margin: 0 0 12px; font-size: 1rem; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
h2 small, h3 small { font-weight: 400; color: var(--texto-suave); font-size: .78rem; }
h3 { font-size: .9rem; margin: 16px 0 8px; }
.paso { display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: var(--primario); color: #fff; font-size: .8rem; }
.suave { color: var(--texto-suave); font-size: .85rem; }

.paciente { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; padding: 14px 18px; }
.paciente div { display: grid; gap: 1px; }
.paciente small { font-size: .7rem; text-transform: uppercase; letter-spacing: .04em; color: var(--texto-suave); }
.paciente strong { font-size: .9rem; }
.paciente span { font-size: .78rem; color: var(--texto-suave); }

.buscador { position: relative; }
.buscador input { width: 100%; padding: 11px 14px; border: 1.5px solid var(--borde); border-radius: 10px; font-size: .95rem; }
.buscador input:focus { outline: 2px solid var(--primario); border-color: transparent; }
.resultados { list-style: none; margin: 6px 0 0; padding: 4px; border: 1px solid var(--borde); border-radius: 10px; background: var(--superficie); display: grid; gap: 2px; }
.resultados button { width: 100%; display: flex; gap: 10px; align-items: center; text-align: left; padding: 7px 8px; border: 0; background: none; border-radius: 7px; cursor: pointer; font-size: .9rem; }
.resultados button:hover, .resultados button:focus-visible { background: var(--primario-suave); }

.elegidos { list-style: none; margin: 12px 0 0; padding: 0; display: grid; gap: 8px; }
.elegidos li { display: grid; grid-template-columns: auto 1fr auto auto; gap: 12px; align-items: center; border: 1px solid var(--borde); border-radius: 10px; padding: 10px 12px; background: var(--fondo); }
.elegidos li.falta { border-color: #e9a23b; background: #fff8ec; }
.info { display: grid; gap: 3px; }
.info small { color: var(--texto-suave); font-size: .75rem; }
.tags { display: flex; gap: 6px; flex-wrap: wrap; }
.tag { font-size: .7rem; font-weight: 600; padding: 2px 7px; border-radius: 999px; background: #e8edf4; color: #44546a; }
.tag.mc { background: #fde8e8; color: #a12b2b; }
.tag.ar { background: #eae4fb; color: #5a35a8; }
.lados { display: flex; gap: 4px; }
.lados button, .seg button { padding: 6px 12px; border: 1.5px solid var(--borde); background: var(--superficie); border-radius: 8px; cursor: pointer; font-size: .84rem; }
.lados button.on, .seg button.on { background: var(--primario); border-color: var(--primario); color: #fff; }
.seg button:disabled { opacity: .4; cursor: not-allowed; }
.seg { display: flex; flex-wrap: wrap; gap: 4px; }
.seg.sub { margin-top: 4px; }
.quitar { border: 0; background: none; font-size: 1.3rem; color: var(--texto-suave); cursor: pointer; }

.grilla { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px 18px; }
.campo { display: grid; gap: 5px; align-content: start; }
.campo.ancho { grid-column: 1 / -1; }
.campo > label, .etq { font-size: .78rem; font-weight: 600; color: var(--texto-suave); }
.campo input, .fila input, .cual { padding: 7px 10px; border: 1.5px solid var(--borde); border-radius: 8px; font-size: .88rem; background: var(--superficie); }
.campo.pide, .preg.pide { background: #fff8ec; border-radius: 10px; outline: 1.5px solid #f0cf91; outline-offset: 4px; }
.fila { display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-end; }
.fila label { display: grid; gap: 3px; font-size: .75rem; color: var(--texto-suave); }
.fila.cols label { flex: 1 1 120px; }
.fila.cols input { width: 100%; }
.fuente { font-size: .72rem; color: #2f7d4f; }
.fuente:empty { display: none; }
.previos { margin: 0; padding-left: 18px; font-size: .84rem; }

.mc-card { border-color: #f1c4c4; }
.riesgo { display: flex; gap: 8px; font-size: .84rem; padding: 8px 10px; background: #f6f7f9; border-radius: 8px; }
.factores { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 6px; }
.factor { display: grid; grid-template-columns: 36px 1fr; grid-template-rows: auto auto; column-gap: 8px; text-align: left; padding: 7px 9px; border: 1px solid var(--borde); border-radius: 8px; background: var(--superficie); cursor: pointer; }
.factor .valor { grid-row: span 2; align-self: center; text-align: center; font-weight: 700; font-size: .8rem; border-radius: 6px; padding: 3px 0; background: #e8edf4; color: #44546a; }
.factor.si { border-color: #e7a6a6; background: #fff5f5; }
.factor.si .valor { background: #c0392b; color: #fff; }
.factor .txt { font-size: .84rem; font-weight: 600; }
.factor small { font-size: .7rem; color: var(--texto-suave); }
.factor.si small { color: #2f7d4f; }
.trr { display: flex; gap: 14px; flex-wrap: wrap; align-items: center; font-size: .84rem; margin-top: 8px; }
.renal { margin-top: 12px; padding: 10px 12px; border-radius: 10px; background: #f3f8f4; border: 1px solid #cfe5d6; display: grid; gap: 6px; }
.renal.alerta { background: #fff8ec; border-color: #f0cf91; }
.renal.critico { background: #fff1f1; border-color: #e7a6a6; }
.tfg { display: grid; justify-items: center; padding: 0 10px; }
.tfg strong { font-size: 1.4rem; }
.tfg small { font-size: .68rem; color: var(--texto-suave); }
.msj { margin: 0; color: #a8650a; font-size: .82rem; }
.autoriza { display: flex; gap: 8px; margin-top: 10px; padding: 9px 12px; border: 1.5px solid #c0392b; border-radius: 8px; font-size: .86rem; background: #fff; }
.metformina { margin: 10px 0 0; padding: 8px 12px; background: #fff8ec; border-left: 4px solid #e9a23b; font-size: .85rem; }
.reacciones { display: grid; gap: 8px; }
.preg { display: grid; grid-template-columns: 1fr auto; gap: 4px 12px; align-items: center; padding: 4px 0; font-size: .88rem; }
.preg .fuente { grid-column: 1 / -1; }
.cual { max-width: 420px; }
.btn.niega { justify-self: start; background: #2f7d4f; }
.nota { margin: 0; font-size: .82rem; }
.premed { margin-top: 12px; padding: 10px 12px; background: #fff5f5; border: 1px solid #e7a6a6; border-radius: 10px; }
.premed h3 { margin: 0 0 6px; }
.premed p { margin: 0 0 4px; font-size: .86rem; }
.premed small { color: var(--texto-suave); font-size: .75rem; }

/* La lista del buscador de diagnóstico debe quedar sobre el pie fijo */
#sec-datos { position: relative; z-index: 6; }
.pie { position: sticky; bottom: 10px; z-index: 5; display: flex; justify-content: space-between; align-items: center; gap: 14px; flex-wrap: wrap; box-shadow: 0 6px 24px rgba(15, 30, 60, .12); }
.estado { display: grid; gap: 4px; }
.faltan { color: #a8650a; }
.listo { color: #2f7d4f; }
.lista-pend { margin: 0; padding-left: 18px; font-size: .84rem; }
.btn { border: 0; background: var(--primario); color: #fff; padding: 9px 16px; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: .88rem; }
.btn.grande { padding: 12px 20px; font-size: .95rem; }
.btn.deshab { opacity: .55; }
.link { border: 0; background: none; color: var(--primario); cursor: pointer; text-decoration: underline; padding: 0; font-size: .84rem; text-align: left; }
.resultado { border-color: #9fd3b0; background: #f3faf5; }
.resultado ul { margin: 0 0 12px; padding-left: 18px; font-size: .9rem; display: grid; gap: 3px; }

/* ---------- impresión ---------- */
.hoja .pagina { page-break-after: always; font-size: 10pt; }
.hoja .pagina:last-child { page-break-after: auto; }
.hoja .membrete { display: grid; grid-template-columns: 70px 1fr auto; gap: 12px; align-items: center; margin-bottom: 8px; }
.hoja .logo { background: #2a5aa8; color: #fff; font-size: 6.5pt; padding: 6px; line-height: 1.2; }
.hoja h1 { font-size: 14pt; font-weight: 400; color: #555; margin: 0; line-height: 1.1; }
.hoja h1 b { color: #333; }
.hoja .nro { font-size: 9pt; text-align: right; }
.hoja h4 { margin: 10px 0 4px; font-size: 9.5pt; background: #8d939b; color: #fff; padding: 2px 6px; }
.hoja .t { width: 100%; border-collapse: collapse; }
.hoja .t td, .hoja .t th { border: 1px solid #aab; padding: 3px 6px; font-size: 8pt; color: #555; vertical-align: top; }
.hoja .t b { display: block; color: #000; font-size: 9.5pt; }
.hoja .t b.inl { display: inline; float: right; }
.hoja .chk { display: flex; gap: 14px; flex-wrap: wrap; margin: 4px 0; }
.hoja .prest { margin: 4px 0; padding-left: 0; list-style: none; columns: 2; }
.hoja .caja { border: 1px solid #aab; padding: 6px 8px; margin: 4px 0; min-height: 28px; }
.hoja .preguntas { margin: 4px 0; padding-left: 18px; display: grid; gap: 3px; }
.hoja .cons { padding-left: 18px; display: grid; gap: 4px; }
.hoja .firmas td { height: 50px; }
.hoja .firma { margin-top: 16mm; display: flex; justify-content: center; }
.hoja .firma span { border-top: 1px solid #000; padding-top: 4px; min-width: 80mm; text-align: center; font-size: 9pt; }
</style>
