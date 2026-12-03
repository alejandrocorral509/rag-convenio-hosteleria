# Preguntas para evaluar el RAG del convenio de hostelería de Cádiz.
# Las preguntas están escritas por mí, como las haría un compañero del bar.
# Las respuestas y los artículos están comprobados en convenio-limpio.txt.
#
# Tipos:
#   directa       -> usa palabras parecidas a las del convenio
#   sinonimo      -> dice lo mismo con otras palabras ("comer" -> manutención)
#   cifra         -> la respuesta es un importe o sale de una tabla
#   sin_respuesta -> el convenio no lo regula: el RAG debe reconocerlo
#   ambigua       -> admite varias interpretaciones

PREGUNTAS = [
    # --- Directas ---
    {
        "pregunta": "¿Cuánto tiempo de descanso dentro de la jornada tengo?",
        "respuesta": "15 minutos si la jornada es continuada, y cuentan como tiempo de trabajo. La empresa decide cuándo",
        "articulos": ["Art. 20"],
        "tipo": "directa",
    },
    {
        "pregunta": "¿Quién elige las vacaciones?",
        "respuesta": "La empresa, de común acuerdo con el comité o los delegados de personal. Se pueden dividir en 2 periodos como máximo y hay que avisar con al menos 2 meses de antelación",
        "articulos": ["Art. 24"],
        "tipo": "directa",
    },
    {
        "pregunta": "¿Cuántos días de vacaciones me corresponden?",
        "respuesta": "30 días, y no se pueden cambiar por dinero",
        "articulos": ["Art. 24"],
        "tipo": "directa",
    },
    {
        "pregunta": "¿Cuántas horas máximo puedo echar al día?",
        "respuesta": "40 horas a la semana. El convenio solo fija un tope de 9 horas diarias cuando la empresa reparte la jornada de forma irregular",
        "articulos": ["Art. 20"],
        "tipo": "directa",
    },
    {
        "pregunta": "¿Me deben pagar más por trabajar festivos?",
        "respuesta": "Sí: o se pagan con un recargo del 150 %, o se suman a las vacaciones, o se disfrutan en bloque. Elige el trabajador avisando por escrito antes del 31 de diciembre",
        "articulos": ["Art. 23"],
        "tipo": "directa",
    },
    {
        "pregunta": "¿Me deben pagar las horas extras?",
        "respuesta": "Sí, con un 75 % más sobre el valor de la hora ordinaria. Además, no se permiten horas extra habituales",
        "articulos": ["Art. 21"],
        "tipo": "directa",
    },
    {
        "pregunta": "¿Cuántas horas deben pasar entre jornada y jornada?",
        "respuesta": "12 horas, salvo en el cambio de turno de noche a mañana, que se compensa",
        "articulos": ["Art. 20"],
        "tipo": "directa",
    },
    # --- Sinónimos ---
    {
        "pregunta": "¿Me deberían pagar más por la noche?",
        "respuesta": "Sí, al menos un 25 % más sobre el salario base por las horas entre las 22:00 y las 6:00 (nocturnidad)",
        "articulos": ["Art. 7"],
        "tipo": "sinonimo",
    },
    {
        "pregunta": "¿Tengo baja por paternidad o maternidad?",
        "respuesta": "Sí: 16 semanas para cada progenitor, de las que las 6 primeras tras el parto son obligatorias (26 semanas en familias monoparentales)",
        "articulos": ["Art. 27"],
        "tipo": "sinonimo",
    },
    {
        "pregunta": "¿El uniforme me lo debe proporcionar la empresa?",
        "respuesta": "Sí: 2 equipos al año (verano e invierno) y al menos 2 pares de zapatos. Si no lo da, debe pagar 25,45 € al mes en 2026 (el artículo dice 24,35 €, que es la cifra de 2025)",
        "articulos": ["Art. 10", "Anexo III"],
        "tipo": "sinonimo",
    },
    {
        "pregunta": "Si tengo que comer en mi jornada, ¿me tengo que llevar yo la comida?",
        "respuesta": "No, si el local sirve comidas: hay derecho a manutención, o a cobrar 39,04 € al mes en su lugar en 2026 (el artículo dice 37,36 €, la cifra de 2025). En cafeterías decide la empresa",
        "articulos": ["Art. 11", "Anexo III"],
        "tipo": "sinonimo",
    },
    {
        "pregunta": "¿Cuántos días de permiso me dan si me caso?",
        "respuesta": "18 días naturales",
        "articulos": ["Art. 25"],
        "tipo": "sinonimo",
    },
    # --- Cifras ---
    {
        "pregunta": "¿Qué salario bruto le corresponde a un camarero?",
        "respuesta": "El camarero está en el Grupo 4. Salario base mensual en 2026: 1.411,04 € (establecimiento A), 1.277,17 € (B) o 1.253,89 € (C)",
        "articulos": ["Anexo II", "Anexo III"],
        "tipo": "cifra",
    },
    {
        "pregunta": "¿Cuánto cobra a la hora un camarero en Cádiz?",
        "respuesta": "No viene directamente: se calcula como salario base x 12 / 1.800 horas. En 2026, unos 9,41 € (A), 8,51 € (B) u 8,36 € (C) brutos",
        "articulos": ["Anexo II", "Anexo III", "Art. 7", "Art. 20"],
        "tipo": "cifra",
    },
    # --- Sin respuesta ---
    {
        "pregunta": "¿Cuánto debería cobrar neto por hora?",
        "respuesta": "El convenio no lo regula: solo da importes brutos. El neto depende del IRPF y de la Seguridad Social de cada persona",
        "articulos": [],
        "tipo": "sin_respuesta",
    },
    {
        "pregunta": "¿Cuántos días de asuntos propios tengo?",
        "respuesta": "El convenio no lo regula",
        "articulos": [],
        "tipo": "sin_respuesta",
    },
    # --- Ambiguas ---
    {
        "pregunta": "¿Cuál es el máximo de días que puedo estar sin vacaciones?",
        "respuesta": "El convenio no fija un máximo de días seguidos, pero las vacaciones van por año natural: hay que disfrutarlas antes del 31 de diciembre",
        "articulos": ["Art. 24"],
        "tipo": "ambigua",
    },
    {
        "pregunta": "¿Cuántos días libres me dan al año?",
        "respuesta": "Depende: 30 días de vacaciones (Art. 24), 3 días de descanso cada 2 semanas, o 2 días por semana si el centro tiene más de 20 trabajadores (Art. 22), y los festivos trabajados se compensan (Art. 23)",
        "articulos": ["Art. 24", "Art. 22", "Art. 23"],
        "tipo": "ambigua",
    },
    # --- Segunda tanda ---
    {
        "pregunta": "¿Existe un plus por transporte?",
        "respuesta": "Sí, por cada día trabajado: 3,02 € en 2026 (3,96 € en hoteles fuera del casco urbano). El artículo dice 2,89 €, que es la cifra de 2025",
        "articulos": ["Art. 9", "Anexo III"],
        "tipo": "cifra",
    },
    {
        "pregunta": "¿Cuántas pagas extras tengo?",
        "respuesta": "Tres: julio y diciembre (una mensualidad cada una, antes del día 15) y octubre (30 días de salario base más antigüedad)",
        "articulos": ["Art. 8"],
        "tipo": "directa",
    },
    {
        "pregunta": "¿Cuánto tiempo es el periodo de prueba?",
        "respuesta": "El convenio no lo fija: remite al Acuerdo Laboral Estatal de Hostelería (ALEH)",
        "articulos": ["Art. 36"],
        "tipo": "sin_respuesta",
    },
    {
        "pregunta": "¿Cuánto tiempo tiene que haber de preaviso si me voy de la empresa?",
        "respuesta": "4 días para un camarero (15 días para jefes y encargados). Si no avisas, te pueden descontar un día de salario por cada día de retraso",
        "articulos": ["Art. 46"],
        "tipo": "directa",
    },
    {
        "pregunta": "Si muere un familiar, ¿tengo permiso para faltar?",
        "respuesta": "Sí: 3 días laborables (4 si es fuera de la provincia) por cónyuge, padres, hijos, nietos, hermanos o suegros y cuñados",
        "articulos": ["Art. 25"],
        "tipo": "sinonimo",
    },
    {
        "pregunta": "Si tengo un examen del carnet de coche, ¿puedo faltar?",
        "respuesta": "No está previsto: el permiso por exámenes (hasta 3 días) es solo para la ESO o estudios superiores en centros oficiales",
        "articulos": ["Art. 25"],
        "tipo": "sin_respuesta",
    },
    {
        "pregunta": "¿Cuántos días puedo estar de baja por enfermedad?",
        "respuesta": "El convenio no fija cuánto dura la baja (eso es de la Seguridad Social). Sí dice que la empresa complementa con un 25 % de la base de cotización desde el 4.º día (desde el 1.º si es accidente laboral) y hasta 18 meses",
        "articulos": ["Art. 28"],
        "tipo": "ambigua",
    },
    {
        "pregunta": "¿Cuánto me tienen que pagar?",
        "respuesta": "Depende del grupo profesional y del tipo de establecimiento. El mínimo del convenio en 2026 es 1.253,89 € al mes; un camarero (Grupo 4) cobra entre 1.253,89 € y 1.411,04 €",
        "articulos": ["Anexo II", "Anexo III"],
        "tipo": "ambigua",
    },
    {
        "pregunta": "¿Las propinas las deben coger todos?",
        "respuesta": "El convenio no regula las propinas. Como mucho, el Art. 5 respeta los acuerdos de cada empresa sobre 'porcentajes de servicio'",
        "articulos": [],
        "tipo": "sin_respuesta",
    },
    {
        "pregunta": "Si alguien está a jornada parcial, ¿le corresponden propinas?",
        "respuesta": "El convenio no regula las propinas. Como mucho, el Art. 5 respeta los acuerdos de cada empresa sobre 'porcentajes de servicio'",
        "articulos": [],
        "tipo": "sin_respuesta",
    },
    {
        "pregunta": "¿Cobro más por antigüedad?",
        "respuesta": "Sí: un % sobre una base de 653,98 € en 2026 (el artículo dice 625,82 €, la de 2025). Con 5 años, un 4 % (unos 26,16 € al mes)",
        "articulos": ["Art. 6", "Anexo III"],
        "tipo": "cifra",
    },
    {
        "pregunta": "¿Cuántos años de antigüedad tengo que tener para cobrar más?",
        "respuesta": "5 años en la empresa (4 %). Después sube cada 5 años: 8 % a los 10, 12 % a los 15, 16 % a los 20 y 20 % a los 25",
        "articulos": ["Art. 6"],
        "tipo": "directa",
    },
]
