<script setup>
// Buscador de diagnóstico sobre el servidor terminológico FHIR:
// SNOMED CT restringido por ECL (por defecto, la jerarquía «Hallazgo clínico») + equivalente CIE-10.
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { buscarConceptos, cie10De, ECL_DIAGNOSTICO } from '../utils/terminologia'

const props = defineProps({
  modelValue: { type: Object, default: null }, // { codigo, display, cie10 }
  ecl: { type: String, default: ECL_DIAGNOSTICO },
  id: { type: String, default: () => `diag-${Math.random().toString(36).slice(2, 8)}` },
  placeholder: { type: String, default: 'Busque por nombre del diagnóstico (SNOMED CT)…' }
})
const emit = defineEmits(['update:modelValue'])

const texto = ref('')
const editando = ref(!props.modelValue)
const resultados = ref([])
const activo = ref(-1)
const cargando = ref(false)
const error = ref('')
const abierto = computed(() => editando.value && texto.value.trim().length >= 3)
const entrada = ref(null)

let timer
let control
watch(texto, (t) => {
  clearTimeout(timer)
  control?.abort()
  error.value = ''
  if (t.trim().length < 3) {
    resultados.value = []
    cargando.value = false
    return
  }
  cargando.value = true
  timer = setTimeout(async () => {
    control = new AbortController()
    try {
      resultados.value = await buscarConceptos(t, { ecl: props.ecl, signal: control.signal })
      activo.value = resultados.value.length ? 0 : -1
      cargando.value = false
    } catch (e) {
      if (e.name === 'AbortError') return
      error.value = e.message.startsWith('Servidor') ? e.message : 'No se pudo conectar con el servidor terminológico'
      resultados.value = []
      cargando.value = false
    }
  }, 220)
})
onBeforeUnmount(() => {
  clearTimeout(timer)
  control?.abort()
})

async function elegir(c) {
  editando.value = false
  texto.value = ''
  resultados.value = []
  const valor = { codigo: c.codigo, display: c.display, cie10: undefined }
  emit('update:modelValue', valor)
  let cie10 = null
  try {
    cie10 = await cie10De(c.codigo)
  } catch {
    /* sin mapeo disponible */
  }
  // Solo si el usuario no eligió otro concepto mientras tanto
  if (props.modelValue?.codigo === c.codigo) emit('update:modelValue', { ...valor, cie10 })
}
function cambiar() {
  editando.value = true
  nextTick(() => entrada.value?.focus())
}
function tecla(ev) {
  const n = resultados.value.length
  if (ev.key === 'ArrowDown' && n) { activo.value = (activo.value + 1) % n; ev.preventDefault() }
  else if (ev.key === 'ArrowUp' && n) { activo.value = (activo.value - 1 + n) % n; ev.preventDefault() }
  else if (ev.key === 'Enter' && activo.value >= 0) { elegir(resultados.value[activo.value]); ev.preventDefault() }
  else if (ev.key === 'Escape') {
    texto.value = ''
    if (props.modelValue) editando.value = false
  }
}
// Si el valor cambia desde fuera (otro paciente), se muestra el elegido
watch(() => props.modelValue, (v) => { if (v) editando.value = false; else editando.value = true })

// Resalta lo escrito dentro de cada resultado
function partes(display) {
  const q = texto.value.trim().split(/\s+/)[0]
  const norm = display.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
  const i = norm.indexOf(q.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase())
  return i < 0 ? [display, '', ''] : [display.slice(0, i), display.slice(i, i + q.length), display.slice(i + q.length)]
}
</script>

<template>
  <div class="buscador-diag">
    <div v-if="!editando && modelValue" class="elegido">
      <div>
        <strong>{{ modelValue.display }}</strong>
        <small>
          SNOMED CT {{ modelValue.codigo }} ·
          <template v-if="modelValue.cie10 === undefined">CIE-10 …</template>
          <template v-else-if="modelValue.cie10">CIE-10 {{ modelValue.cie10 }}</template>
          <template v-else>sin mapeo a CIE-10</template>
        </small>
      </div>
      <button type="button" class="cambiar" @click="cambiar">Cambiar</button>
    </div>
    <template v-else>
      <input
        :id="id" ref="entrada" v-model="texto" type="search" autocomplete="off" :placeholder="placeholder"
        role="combobox" :aria-expanded="abierto" :aria-controls="`${id}-lista`"
        :aria-activedescendant="activo >= 0 ? `${id}-op-${activo}` : undefined"
        @keydown="tecla"
      />
      <div v-if="abierto" class="panel">
        <p v-if="error" class="estado error">{{ error }}</p>
        <p v-else-if="cargando && !resultados.length" class="estado">Buscando…</p>
        <p v-else-if="!resultados.length" class="estado">Sin resultados en «Hallazgo clínico».</p>
        <ul v-else :id="`${id}-lista`" role="listbox">
          <li
            v-for="(c, i) in resultados" :id="`${id}-op-${i}`" :key="c.codigo" role="option" :aria-selected="i === activo"
            :class="{ on: i === activo }" @mousedown.prevent="elegir(c)" @mouseenter="activo = i"
          >
            <span>{{ partes(c.display)[0] }}<mark>{{ partes(c.display)[1] }}</mark>{{ partes(c.display)[2] }}</span>
            <small>{{ c.codigo }}</small>
          </li>
        </ul>
      </div>
      <button v-if="modelValue" type="button" class="link" @click="editando = false; texto = ''">Mantener «{{ modelValue.display }}»</button>
    </template>
  </div>
</template>

<style scoped>
.buscador-diag { position: relative; display: grid; gap: 4px; }
input { width: 100%; padding: 7px 10px; border: 1.5px solid var(--borde); border-radius: 8px; font-size: .88rem; background: var(--superficie); }
input:focus { outline: 2px solid var(--primario); border-color: transparent; }
.panel { position: absolute; top: 38px; left: 0; right: 0; z-index: 20; background: var(--superficie); border: 1px solid var(--borde); border-radius: 10px; box-shadow: 0 10px 30px rgba(15, 30, 60, .15); max-height: 320px; overflow-y: auto; }
ul { list-style: none; margin: 0; padding: 4px; }
li { display: flex; justify-content: space-between; gap: 12px; align-items: baseline; padding: 7px 9px; border-radius: 7px; cursor: pointer; font-size: .88rem; }
li.on { background: var(--primario-suave); }
li small { color: var(--texto-suave); font-size: .72rem; white-space: nowrap; }
mark { background: #fff0b3; color: inherit; border-radius: 2px; }
.estado { margin: 0; padding: 10px 12px; font-size: .84rem; color: var(--texto-suave); }
.estado.error { color: #a12b2b; }
.elegido { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 7px 10px; border: 1.5px solid #9fd3b0; background: #f3faf5; border-radius: 8px; }
.elegido div { display: grid; gap: 1px; }
.elegido strong { font-size: .9rem; font-weight: 600; }
.elegido small { font-size: .72rem; color: var(--texto-suave); }
.cambiar { border: 1px solid var(--borde); background: var(--superficie); border-radius: 7px; padding: 5px 10px; cursor: pointer; font-size: .8rem; }
.link { justify-self: start; border: 0; background: none; color: var(--primario); cursor: pointer; text-decoration: underline; padding: 0; font-size: .78rem; }
</style>
