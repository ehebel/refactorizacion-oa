// Cliente del servidor terminológico FHIR (R4) para los buscadores de diagnóstico.
// En desarrollo, Vite redirige /fhir al servidor (ver vite.config.js), porque este no envía cabeceras CORS.
// Otra URL: VITE_FHIR_BASE=https://servidor/fhir npm run dev

export const FHIR_BASE = import.meta.env.VITE_FHIR_BASE ?? '/fhir'
export const SNOMED = 'http://snomed.info/sct'
export const CIE10 = 'http://hl7.org/fhir/sid/icd-10'

// Diagnósticos: toda la jerarquía «Hallazgo clínico» de SNOMED CT
export const ECL_DIAGNOSTICO = '<< 404684003 |Hallazgo clínico|'
// Motivo de solicitud del examen: hallazgos o situaciones con contexto explícito
// (sospecha de…, antecedente de…, control de…)
export const ECL_MOTIVO = '<< 404684003 |Hallazgo clínico| OR << 243796009 |Situación con contexto explícito|'
// Mapa SNOMED CT → CIE-10 (refset de mapeo extendido 447562003)
const MAPA_CIE10 = `${SNOMED}?fhir_cm=447562003`

async function fhirGet(ruta, params, signal) {
  const url = `${FHIR_BASE}/${ruta}?${new URLSearchParams(params)}`
  const resp = await fetch(url, { headers: { Accept: 'application/fhir+json' }, signal })
  const cuerpo = await resp.json().catch(() => null)
  if (!resp.ok) {
    const detalle = cuerpo?.issue?.[0]?.details?.text ?? cuerpo?.issue?.[0]?.diagnostics
    throw new Error(detalle ? `Servidor terminológico: ${detalle}` : `Servidor terminológico no disponible (HTTP ${resp.status})`)
  }
  return cuerpo
}

const normalizar = (t) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()

// El servidor devuelve las coincidencias ordenadas por código: se reordenan por relevancia
// (término exacto, luego los que empiezan con lo escrito, luego los más cortos).
function puntaje(display, consulta) {
  const d = normalizar(display)
  const q = normalizar(consulta.trim())
  if (d === q) return 0
  if (d.startsWith(q)) return 1
  const palabras = q.split(/\s+/)
  if (d.split(/[^a-z0-9]+/).some((w) => w.startsWith(palabras[0]))) return 2
  return 3
}

/**
 * Busca conceptos que cumplen la ECL cuya descripción coincide con el texto.
 * @returns {Promise<{codigo: string, display: string}[]>}
 */
export async function buscarConceptos(texto, { ecl = ECL_DIAGNOSTICO, limite = 15, signal } = {}) {
  const vs = await fhirGet(
    'ValueSet/$expand',
    {
      url: `${SNOMED}?fhir_vs=ecl/${ecl}`,
      filter: texto.trim(),
      count: 60,
      activeOnly: 'true',
      displayLanguage: 'es'
    },
    signal
  )
  return (vs.expansion?.contains ?? [])
    .map((c) => ({ codigo: c.code, display: c.display, p: puntaje(c.display, texto) }))
    .sort((a, b) => a.p - b.p || a.display.length - b.display.length || a.display.localeCompare(b.display, 'es'))
    .slice(0, limite)
    .map(({ codigo, display }) => ({ codigo, display }))
}

const cacheCie10 = new Map()
/** Código CIE-10 equivalente de un concepto SNOMED CT (o null si no hay mapeo). */
export function cie10De(codigo) {
  if (!cacheCie10.has(codigo)) {
    cacheCie10.set(
      codigo,
      fhirGet('ConceptMap/$translate', { url: MAPA_CIE10, system: SNOMED, code: codigo })
        .then((r) => {
          const match = r.parameter?.find((p) => p.name === 'match')
          return match?.part?.find((p) => p.name === 'concept')?.valueCoding?.code ?? null
        })
        .catch((err) => {
          cacheCie10.delete(codigo)
          throw err
        })
    )
  }
  return cacheCie10.get(codigo)
}
