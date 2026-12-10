// Pacientes y contextos de atención FICTICIOS para el prototipo de OA con encuestas.
// Simulan lo que el RCE ya sabe del paciente (diagnósticos, recetas, laboratorio,
// alergias, historial de imagenología, cama) para demostrar la precarga.

const hoy = new Date()
const haceDias = (n) => {
  const d = new Date(hoy)
  d.setDate(d.getDate() - n)
  return d.toISOString().slice(0, 10)
}
const nacidoHace = (anios, dias = 40) => {
  const d = new Date(hoy)
  d.setFullYear(d.getFullYear() - anios)
  d.setDate(d.getDate() - dias)
  return d.toISOString().slice(0, 10)
}

export const PROFESIONAL = { nombre: 'Dra. Ana Rojas Pérez', run: '11.111.111-1', especialidad: 'Medicina interna' }

export const PACIENTES = [
  {
    id: 'amb',
    escenario: 'Policlínico · control ambulatorio',
    resumen: 'Mujer de 62 años, diabética y usuaria de metformina, con creatinina reciente',
    paciente: { nombre: 'María Soto Fuentes', run: '9.876.543-2', nacimiento: nacidoHace(62), sexo: 'F', ficha: '100231', prevision: 'FONASA B', telefono: '+56 9 1234 5678' },
    contexto: { flujo: 'ambulatorio', unidad: 'AMBULATORIO', origen: 'Agenda de policlínico de medicina interna' },
    diagnosticoAtencion: { snomed: '21522001', display: 'dolor abdominal', cie10: 'R10.4' },
    diagnosticos: [
      { codigo: 'E11.9', nombre: 'Diabetes mellitus tipo 2', fuente: 'Programa cardiovascular' },
      { codigo: 'I10', nombre: 'Hipertensión esencial', fuente: 'Programa cardiovascular' }
    ],
    recetas: [
      { farmaco: 'Metformina 850 mg', fecha: haceDias(26) },
      { farmaco: 'Losartán 50 mg', fecha: haceDias(26) }
    ],
    laboratorio: { creatinina: { valor: 0.9, fecha: haceDias(13) } },
    alergias: [],
    habitos: { tabaquismo: null },
    embarazoRegistrado: null,
    imagenesPrevias: [
      { fecha: haceDias(630), examen: 'TC de abdomen y pelvis con contraste', contraste: true },
      { fecha: haceDias(240), examen: 'Radiografía de tórax PA y lateral', contraste: false }
    ],
    antecedentes: { cancer: '', tratamiento: '', cirugias: 'Colecistectomía (2019)' }
  },
  {
    id: 'urg',
    escenario: 'Urgencia · DAU en box',
    resumen: 'Hombre de 70 años con insuficiencia cardíaca, sin creatinina en la ficha',
    paciente: { nombre: 'Juan Pérez Muñoz', run: '5.432.109-8', nacimiento: nacidoHace(70), sexo: 'M', ficha: '088410', prevision: 'FONASA A', telefono: '+56 9 8765 4321' },
    contexto: { flujo: 'urgencia', unidad: 'URGENCIA', origen: 'DAU n.º 17244312 · Box 4 · categoría C2' },
    diagnosticoAtencion: { snomed: '29857009', display: 'dolor de pecho', cie10: 'R07.4' },
    diagnosticos: [{ codigo: 'I50.0', nombre: 'Insuficiencia cardíaca congestiva', fuente: 'Lista de problemas' }],
    recetas: [{ farmaco: 'Furosemida 40 mg', fecha: haceDias(60) }],
    laboratorio: { creatinina: null },
    alergias: [],
    habitos: { tabaquismo: { fuma: true, detalle: '10 cigarrillos al día, hace 40 años' } },
    embarazoRegistrado: null,
    imagenesPrevias: [],
    antecedentes: { cancer: '', tratamiento: '', cirugias: '' }
  },
  {
    id: 'upc',
    escenario: 'Hospitalizado · UPC',
    resumen: 'Mujer de 34 años en UPC, asmática, con reacción previa a medio de contraste y función renal disminuida',
    paciente: { nombre: 'Camila Navarro Lagos', run: '18.765.432-1', nacimiento: nacidoHace(34), sexo: 'F', ficha: '154902', prevision: 'FONASA C', telefono: '+56 9 5555 0000' },
    contexto: {
      flujo: 'hospitalizado',
      unidad: 'UPC',
      subunidad: 'UCI',
      origen: 'Gestión de camas · UCI',
      cama: { sala: 'Sala 3', cama: '12', aislamiento: 'Contacto (KPC)', anexo: '452 310' }
    },
    diagnosticoAtencion: { snomed: '91302008', display: 'sepsis', cie10: 'A41.9' },
    diagnosticos: [
      { codigo: 'J45.9', nombre: 'Asma, no especificada', fuente: 'Lista de problemas' },
      { codigo: 'N17.9', nombre: 'Insuficiencia renal aguda, no especificada', fuente: 'Epicrisis en curso' }
    ],
    recetas: [{ farmaco: 'Salbutamol inhalador', fecha: haceDias(3) }],
    laboratorio: { creatinina: { valor: 2.4, fecha: haceDias(1) } },
    alergias: [{ agente: 'Medio de contraste yodado', reaccion: 'Urticaria generalizada (2024)', tratada: true }],
    habitos: { tabaquismo: { fuma: false } },
    embarazoRegistrado: null,
    imagenesPrevias: [{ fecha: haceDias(500), examen: 'Angio-TC de arterias pulmonares', contraste: true }],
    antecedentes: { cancer: '', tratamiento: '', cirugias: '' }
  }
]
