// Reglas del prototipo de OA de imagenología: precarga desde el RCE, visualización
// condicional y validación (ver referencia/propuesta-encuestas-minimos-clics.md).
import { normalizar } from './filtros'

// ------------------------------------------------------------------ examen
const POLICLINICO = {
  TC: 'TOMOGRAFÍA COMPUTARIZADA', RX: 'RADIOGRAFÍA', ECO: 'ECOGRAFÍA', RM: 'RESONANCIA MAGNÉTICA',
  MG: 'MAMOGRAFÍA', MN: 'MEDICINA NUCLEAR', FL: 'FLUOROSCOPÍA', DXA: 'DENSITOMETRÍA'
}
export const policlinicoDe = (sigla) => POLICLINICO[sigla] ?? `IMAGENOLOGÍA (${sigla})`

// Lleva medio de contraste: ejes LOINC de Playbook (timing / sustancia) o, en el catálogo
// de ejemplo, el nombre del examen. La encuesta de MC aplica a TC.
const CON_MC = /(^|\W)(w contrast|con contraste|con mc|sin y con|angio|uro-tc|trif[aá]sica|perfusi[oó]n)/i
export function llevaContraste(examen, sigla, vocabulario) {
  if (sigla !== 'TC') return false
  const ejes = examen.ejes ?? {}
  const { nombres = {}, nombresEn = {} } = vocabulario
  const partes = [...(ejes.timing ?? []), ...(ejes.sustancia ?? [])].flatMap((c) => [nombres[c] ?? c, nombresEn[c] ?? ''])
  if (partes.some((n) => CON_MC.test(n))) return true
  if (partes.some((n) => /wo contrast|sin contraste/i.test(n))) return false
  return CON_MC.test(normalizar(examen.nombre)) && !/sin contraste$/i.test(examen.nombre)
}
export const esToraxAltaResolucion = (examen) => /alta resoluci|high resolution|\bhr\b/i.test(examen.nombre + ' ' + (examen.nombreLoinc ?? ''))

// ------------------------------------------------------------------ paciente
export function edadEn(nacimiento, fecha = new Date()) {
  const n = new Date(nacimiento)
  let e = fecha.getFullYear() - n.getFullYear()
  if (fecha < new Date(fecha.getFullYear(), n.getMonth(), n.getDate())) e--
  return e
}
export const diasDesde = (iso) => Math.floor((Date.now() - new Date(iso)) / 86400000)
export const fechaCL = (iso) => (iso ? new Date(iso + 'T12:00:00').toLocaleDateString('es-CL') : '')

// TFG CKD-EPI 2021 (sin raza), mL/min/1,73 m²
export function tfgCkdEpi(creatinina, edad, sexo) {
  if (!creatinina || !edad) return null
  const f = sexo === 'F'
  const k = f ? 0.7 : 0.9
  const a = f ? -0.241 : -0.302
  const r = creatinina / k
  return Math.round(142 * Math.min(r, 1) ** a * Math.max(r, 1) ** -1.2 * 0.9938 ** edad * (f ? 1.012 : 1))
}

// Embarazo: se deduce «No aplica» fuera de 10–55 años o en hombres; si está registrado, «Sí»
export function embarazoDeducido(p) {
  const edad = edadEn(p.paciente.nacimiento)
  if (p.embarazoRegistrado === true) return { valor: 'si', fuente: 'Registro RCE: «¿Persona embarazada?»' }
  if (p.paciente.sexo !== 'F') return { valor: 'noaplica', fuente: 'Sexo masculino' }
  if (edad < 10 || edad > 55) return { valor: 'noaplica', fuente: `Edad ${edad} años` }
  return null // hay que preguntarlo
}

// ------------------------------------------------------------------ factores de nefrotoxicidad
const cie = (re) => (p) => p.diagnosticos.find((d) => re.test(d.codigo))
const receta = (re) => (p) => p.recetas.find((r) => re.test(r.farmaco))
export const FACTORES_NEFRO = [
  { id: 'mieloma', texto: 'Mieloma múltiple', buscar: cie(/^C90/) },
  { id: 'diabetes', texto: 'Diabetes', buscar: cie(/^E1[0-4]/) },
  { id: 'miastenia', texto: 'Miastenia gravis', buscar: cie(/^G70/) },
  { id: 'metformina', texto: 'Usuario de metformina', buscar: receta(/metformina/i) },
  { id: 'cardiovascular', texto: 'Enfermedad cardiovascular', buscar: cie(/^I(2[0-5]|4[89]|50)/) },
  { id: 'hta', texto: 'Hipertensión arterial', buscar: cie(/^I1[0-5]/) },
  { id: 'renal', texto: 'Enfermedad renal', buscar: cie(/^N1[7-9]/) },
  { id: 'mayor60', texto: 'Mayor de 60 años', buscar: (p) => (edadEn(p.paciente.nacimiento) > 60 ? { edad: edadEn(p.paciente.nacimiento) } : null) }
]
export const TRR = [
  { id: 'trasplante', texto: 'Trasplante renal', buscar: cie(/^Z94\.0/) },
  { id: 'peritoneo', texto: 'Peritoneodiálisis', buscar: cie(/^Z49\.[02]/) },
  { id: 'hemodialisis', texto: 'Hemodiálisis', buscar: cie(/^(Z99\.2|Z49\.1)/) }
]
export function fuenteFactor(hallazgo) {
  if (!hallazgo) return 'Sin registro en la ficha'
  if (hallazgo.codigo) return `CIE-10 ${hallazgo.codigo} · ${hallazgo.fuente}`
  if (hallazgo.farmaco) return `Receta activa ${fechaCL(hallazgo.fecha)}`
  if (hallazgo.edad) return `Edad ${hallazgo.edad} años`
  return 'RCE'
}

// ------------------------------------------------------------------ premedicación
export const ESQUEMAS = {
  ambulatorio: { titulo: 'Paciente ambulatorio', texto: 'Prednisona 50 mg vía oral 13, 7 y 1 hora antes del examen + clorfenamina 4 mg vía oral 1 hora antes del examen.' },
  urgencia: { titulo: 'Paciente de urgencia u hospitalizado', texto: 'Metilprednisolona 40 mg o hidrocortisona 200 mg IV cada 4 horas hasta la realización del examen + clorfenamina 10 mg IV 1 hora antes de la administración del MC.' },
  metilpred: { titulo: 'Paciente alérgico a metilprednisolona', texto: 'Fosfato sódico de dexametasona 7,5 mg o betametasona 6 mg IV cada 4 horas hasta la realización del examen + clorfenamina 10 mg IV 1 hora antes de la administración del MC.' }
}
export function esquemaPremedicacion(p, procedencia) {
  if (p.alergias.some((a) => /metilprednisolona/i.test(a.agente))) return 'metilpred'
  return procedencia === 'AMBULATORIO' ? 'ambulatorio' : 'urgencia'
}

// ------------------------------------------------------------------ unidad de origen (ítem 2 de la OA de RX)
export const UNIDADES = [
  { id: 'URGENCIA', texto: 'Urgencia' },
  { id: 'AMBULATORIO', texto: 'Ambulatorio' },
  { id: 'PABELLON', texto: 'Pabellón' },
  { id: 'MQI', texto: 'MQI', sub: ['Cirugía', 'Pediatría', 'Medicina'] },
  { id: 'UPC', texto: 'UPC', sub: ['UCI', 'UTI'] }
]
export const requiereDatosHospitalizacion = (unidad) => ['PABELLON', 'MQI', 'UPC'].includes(unidad)
