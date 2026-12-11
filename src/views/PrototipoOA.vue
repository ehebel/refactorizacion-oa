<script setup>
// Prototipo: OA de imagenología con encuesta de medio de contraste, encuesta de TC de tórax
// de alta resolución y consentimiento, con el mínimo de clics (precarga desde el RCE).
import { ref, computed, watch, nextTick } from 'vue'
import { catalogo, vocabulario } from '../store'
import { LADOS, claseModalidad } from '../data/loinc.js'
import { normalizar, requiereLado } from '../utils/filtros'
import { PACIENTES, PROFESIONAL } from '../data/pacientesDemo'
import FormularioOA from '../components/FormularioOA.vue'
import { policlinicoDe, llevaContraste, esToraxAltaResolucion, edadEn } from '../utils/reglasOA'

// ------------------------------------------------------------------ escenario (paciente + contexto)
const pacienteId = ref(PACIENTES[0].id)
const p = computed(() => PACIENTES.find((x) => x.id === pacienteId.value))
const edad = computed(() => edadEn(p.value.paciente.nacimiento))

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
  nextTick(() => entrada.value?.focus())
}
const quitar = (u) => (seleccion.value = seleccion.value.filter((s) => s.uid !== u))
const policlinicos = computed(() => [...new Set(seleccion.value.map((s) => policlinicoDe(s.sigla)))])

// Al cambiar de paciente se parte de cero
watch(pacienteId, () => {
  seleccion.value = []
  clics.value = 0
})

// El formulario de la OA calcula los clics que exigiría el formulario tal como se pidió
const formulario = ref(null)
const clicsOriginal = computed(() => formulario.value?.clicsOriginal ?? null)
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

    <FormularioOA ref="formulario" :paciente="p" :examenes="seleccion" />
  </main>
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
.btn { border: 0; background: var(--primario); color: #fff; padding: 9px 16px; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: .88rem; }
</style>
