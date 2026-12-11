<script setup>
// Buscador SNOMED CT sobre el servidor terminológico FHIR, restringido por una ECL.
// Valor: { codigo, display, cie10? } para un concepto, o { codigo: null, display, libre: true }
// cuando se acepta texto libre (no hay concepto coincidente o el servidor no responde).
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { buscarConceptos, cie10De, ECL_DIAGNOSTICO } from '../utils/terminologia'

const props = defineProps({
  modelValue: { type: Object, default: null },
  ecl: { type: String, default: ECL_DIAGNOSTICO },
  // Nombre del ámbito de la ECL, para los mensajes («Hallazgo clínico», …)
  ambito: { type: String, default: 'Hallazgo clínico' },
  id: { type: String, default: () => `snomed-${Math.random().toString(36).slice(2, 8)}` },
  placeholder: { type: String, default: 'Busque por nombre (SNOMED CT)…' },
  textoLibre: { type: Boolean, default: false }, // permite guardar texto sin código
  mapearCie10: { type: Boolean, default: true } // agrega el código CIE-10 equivalente
})
const emit = defineEmits(['update:modelValue'])

const MIN = 3
const texto = ref('')
const editando = ref(!props.modelValue)
const resultados = ref([])
const activo = ref(-1)
const cargando = ref(false)
const error = ref('')
const entrada = ref(null)
const escrito = computed(() => texto.value.trim())
const abierto = computed(() => editando.value && escrito.value.length >= MIN)
// La opción de texto libre va al final de la lista (índice = nº de resultados)
const conLibre = computed(() => props.textoLibre && escrito.value.length >= MIN && !cargando.value)
const nOpciones = computed(() => resultados.value.length + (conLibre.value ? 1 : 0))
const idxLibre = computed(() => (conLibre.value ? resultados.value.length : -1))

let timer
let control
watch(texto, (t) => {
  clearTimeout(timer)
  control?.abort()
  error.value = ''
  if (t.trim().length < MIN) {
    resultados.value = []
    cargando.value = false
    activo.value = -1
    return
  }
  cargando.value = true
  timer = setTimeout(async () => {
    control = new AbortController()
    try {
      resultados.value = await buscarConceptos(t, { ecl: props.ecl, signal: control.signal })
      cargando.value = false
      activo.value = nOpciones.value ? 0 : -1
    } catch (e) {
      if (e.name === 'AbortError') return
      error.value = e.message.startsWith('Servidor') ? e.message : 'No se pudo conectar con el servidor terminológico'
      resultados.value = []
      cargando.value = false
      activo.value = idxLibre.value
    }
  }, 220)
})
onBeforeUnmount(() => {
  clearTimeout(timer)
  control?.abort()
})

function cerrarCon(valor) {
  editando.value = false
  texto.value = ''
  resultados.value = []
  activo.value = -1
  emit('update:modelValue', valor)
}
async function elegir(c) {
  const valor = { codigo: c.codigo, display: c.display, ...(props.mapearCie10 ? { cie10: undefined } : {}) }
  cerrarCon(valor)
  if (!props.mapearCie10) return
  let cie10 = null
  try {
    cie10 = await cie10De(c.codigo)
  } catch {
    /* sin mapeo disponible */
  }
  // Solo si no se eligió otro concepto mientras tanto
  if (props.modelValue?.codigo === c.codigo) emit('update:modelValue', { ...valor, cie10 })
}
function usarTextoLibre() {
  if (escrito.value.length < MIN) return
  cerrarCon({ codigo: null, display: escrito.value, libre: true })
}
function elegirIndice(i) {
  if (i === idxLibre.value) usarTextoLibre()
  else if (resultados.value[i]) elegir(resultados.value[i])
}
function cambiar() {
  editando.value = true
  // Al corregir un texto libre se parte desde lo escrito
  if (props.modelValue?.libre) texto.value = props.modelValue.display
  nextTick(() => entrada.value?.focus())
}
function tecla(ev) {
  const n = nOpciones.value
  if (ev.key === 'ArrowDown' && n) { activo.value = (activo.value + 1) % n; ev.preventDefault() }
  else if (ev.key === 'ArrowUp' && n) { activo.value = (activo.value - 1 + n) % n; ev.preventDefault() }
  else if (ev.key === 'Enter') {
    ev.preventDefault()
    if (activo.value >= 0) elegirIndice(activo.value)
    else if (props.textoLibre && !cargando.value) usarTextoLibre()
  } else if (ev.key === 'Escape') {
    texto.value = ''
    if (props.modelValue) editando.value = false
  }
}
// Si no hay ningún concepto coincidente, lo escrito se guarda como texto libre al salir del campo
function alSalir() {
  if (props.textoLibre && editando.value && escrito.value.length >= MIN && !cargando.value && !resultados.value.length) usarTextoLibre()
}
// Si el valor cambia desde fuera (otro paciente), se muestra el elegido
watch(() => props.modelValue, (v) => (editando.value = !v))

// Resalta lo escrito dentro de cada resultado
const sinTildes = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
function partes(display) {
  const q = escrito.value.split(/\s+/)[0]
  const i = sinTildes(display).indexOf(sinTildes(q))
  return i < 0 ? [display, '', ''] : [display.slice(0, i), display.slice(i, i + q.length), display.slice(i + q.length)]
}
</script>

<template>
  <div class="buscador-snomed">
    <div v-if="!editando && modelValue" class="elegido" :class="{ libre: modelValue.libre }">
      <div>
        <strong>{{ modelValue.display }}</strong>
        <small v-if="modelValue.libre">Texto libre · sin código SNOMED CT</small>
        <small v-else>
          SNOMED CT {{ modelValue.codigo }}
          <template v-if="mapearCie10">
            ·
            <template v-if="modelValue.cie10 === undefined">CIE-10 …</template>
            <template v-else-if="modelValue.cie10">CIE-10 {{ modelValue.cie10 }}</template>
            <template v-else>sin mapeo a CIE-10</template>
          </template>
        </small>
      </div>
      <button type="button" class="cambiar" @click="cambiar">Cambiar</button>
    </div>
    <template v-else>
      <input
        :id="id" ref="entrada" v-model="texto" type="search" autocomplete="off" :placeholder="placeholder"
        role="combobox" :aria-expanded="abierto" :aria-controls="`${id}-lista`"
        :aria-activedescendant="activo >= 0 ? `${id}-op-${activo}` : undefined"
        @keydown="tecla" @blur="alSalir"
      />
      <div v-if="abierto" class="panel">
        <p v-if="error" class="estado error">{{ error }}</p>
        <p v-else-if="cargando && !resultados.length" class="estado">Buscando…</p>
        <p v-else-if="!resultados.length" class="estado">Sin conceptos coincidentes en «{{ ambito }}».</p>
        <ul :id="`${id}-lista`" role="listbox">
          <li
            v-for="(c, i) in resultados" :id="`${id}-op-${i}`" :key="c.codigo" role="option" :aria-selected="i === activo"
            :class="{ on: i === activo }" @mousedown.prevent="elegir(c)" @mouseenter="activo = i"
          >
            <span>{{ partes(c.display)[0] }}<mark>{{ partes(c.display)[1] }}</mark>{{ partes(c.display)[2] }}</span>
            <small>{{ c.codigo }}</small>
          </li>
          <li
            v-if="conLibre" :id="`${id}-op-${idxLibre}`" role="option" :aria-selected="activo === idxLibre"
            class="opcion-libre" :class="{ on: activo === idxLibre }" @mousedown.prevent="usarTextoLibre" @mouseenter="activo = idxLibre"
          >
            <span>Usar como texto libre: «{{ escrito }}»</span>
            <small>sin código</small>
          </li>
        </ul>
      </div>
      <button v-if="modelValue" type="button" class="link" @mousedown.prevent @click="editando = false; texto = ''">Mantener «{{ modelValue.display }}»</button>
    </template>
  </div>
</template>

<style scoped>
.buscador-snomed { position: relative; display: grid; gap: 4px; }
input { width: 100%; padding: 7px 10px; border: 1.5px solid var(--borde); border-radius: 8px; font-size: .88rem; background: var(--superficie); }
input:focus { outline: 2px solid var(--primario); border-color: transparent; }
.panel { position: absolute; top: 38px; left: 0; right: 0; z-index: 20; background: var(--superficie); border: 1px solid var(--borde); border-radius: 10px; box-shadow: 0 10px 30px rgba(15, 30, 60, .15); max-height: 320px; overflow-y: auto; }
ul { list-style: none; margin: 0; padding: 4px; }
ul:empty { display: none; }
li { display: flex; justify-content: space-between; gap: 12px; align-items: baseline; padding: 7px 9px; border-radius: 7px; cursor: pointer; font-size: .88rem; }
li.on { background: var(--primario-suave); }
li small { color: var(--texto-suave); font-size: .72rem; white-space: nowrap; }
.opcion-libre { border-top: 1px dashed var(--borde); border-radius: 0 0 7px 7px; color: #6b4e00; font-style: italic; }
mark { background: #fff0b3; color: inherit; border-radius: 2px; }
.estado { margin: 0; padding: 10px 12px; font-size: .84rem; color: var(--texto-suave); }
.estado.error { color: #a12b2b; }
.elegido { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 7px 10px; border: 1.5px solid #9fd3b0; background: #f3faf5; border-radius: 8px; }
.elegido.libre { border-color: #f0cf91; background: #fff8ec; }
.elegido div { display: grid; gap: 1px; }
.elegido strong { font-size: .9rem; font-weight: 600; }
.elegido small { font-size: .72rem; color: var(--texto-suave); }
.cambiar { border: 1px solid var(--borde); background: var(--superficie); border-radius: 7px; padding: 5px 10px; cursor: pointer; font-size: .8rem; }
.link { justify-self: start; border: 0; background: none; color: var(--primario); cursor: pointer; text-decoration: underline; padding: 0; font-size: .78rem; }
</style>
