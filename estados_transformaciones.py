"""
estados_transformaciones.py — Estado de implementación regulatoria de las
transformaciones económicas de Cuba 2026, para el Monitor diario de
implementación de reformas (/monitor.html).

Fuente de verdad: solo un documento jurídico (Decreto-Ley, Resolución,
Gaceta Oficial, Ley, Acuerdo del Consejo de Ministros) puede mover el
`estado` de una transformación. Una mención de prensa nunca confirma un
cambio por sí sola — esas viven como señales sin confirmar en la cola de
Notion, nunca en este archivo.

Se puebla incrementalmente: una transformación solo aparece acá una vez
que tuvo al menos un cambio de estado CONFIRMADO. No estar en este
diccionario significa "sin cambios confirmados todavía", no "sin
investigar" ni "sin avance real".

Este archivo se actualiza vía `sincronizar_confirmados.py` a partir de la
cola de señales confirmadas en Notion (Fase 4 del pipeline) — no editar a
mano salvo para pruebas o correcciones puntuales.

`dias_sin_cambio` NO se guarda acá a propósito: es `hoy - fecha_ultimo_cambio`
y se deriva en `generate.py` al momento del build, para no tener un número
que quede obsoleto entre una corrida y la siguiente.

Vacío a propósito (2026-07-17): todavía no hay ninguna señal con
Confirmación="Confirmada" en la cola de Notion. Las 5 entradas que hubo
acá antes eran datos ficticios usados como fixtures para construir el
pipeline (Fases 1-4) y fueron retiradas — nunca fueron hechos reales.
`generate.py` debe renderizar este estado vacío como "monitor en
construcción", no dejar en pantalla el último build con esos fixtures.
"""

ESTADOS_VALIDOS = [
    "anunciada",
    "aprobada_sin_reglamento",
    "reglamentada",
    "vigente",
    "suspendida_revertida",
]

TIPOS_FUENTE_VALIDOS = [
    "Gaceta Oficial",
    "Decreto-Ley",
    "Resolución",
    "Ley",
    "Acuerdo del Consejo de Ministros",
]

ESTADOS_TRANSFORMACIONES = {
    178: {
        "estado": "vigente",
        "fecha_ultimo_cambio": "2026-07-17",
        "ente_rector": "Ministerio de Economía y Planificación (MEP)",
        "evidencia": [
            {
                "url": "https://www.mep.gob.cu/sites/default/files/Documentos/Archivos/goc-2026-o24_0%20DL%20114%20y%20Res%208%20del%20MEP.pdf",
                "tipo_fuente": "Decreto-Ley",
                "fecha": "2026-07-17",
                "fragmento": "TERCERA: El presente Decreto-Ley entra en vigor a los treinta días posteriores a su publicación en la Gaceta Oficial de la República de Cuba.",
            },
            {
                "url": "https://www.facebook.com/gnegocioscuba1/posts/el-decreto-ley-114-y-la-resoluci%C3%B3n-82026-abren-una-nueva-v%C3%ADa-de-asociaci%C3%B3n-entre/823525524110605/",
                "tipo_fuente": "Decreto-Ley",
                "fecha": "2026-07-17",
                "fragmento": "El Decreto-Ley 114 y la Resolución 8/2026 abren una nueva vía de asociación entre entidades estatales y no estatales en Cuba",
            },
            {
                "url": "https://www.tvavila.icrt.cu/nuevo-decreto-ley-regula-asociacion-entre-empresas-estatales-y-no-estatales-en-cuba/",
                "tipo_fuente": "Decreto-Ley",
                "fecha": "2026-07-17",
                "fragmento": "Tanto el Decreto-Ley 114 como la Resolución 8/2026 entrarán en vigor a los 30 días de su publicación en la Gaceta Oficial, es decir, el próximo 2 de abril",
            },
            {
                "url": "https://www.dailymotion.com/video/xa1fd32",
                "tipo_fuente": "Decreto-Ley",
                "fecha": "2026-07-17",
                "fragmento": "El Consejo de Estado de Cuba publicó en la Gaceta Oficial el Decreto Ley 114-2025, que establece por primera vez",
            },
            {
                "url": "https://www.lahabana.gob.cu/post_detalles/es/28035/un-decreto-ley-para-propiciar-una-mayor-articulacion-entre-empresas-estatales-y-no-estatales",
                "tipo_fuente": "Decreto-Ley",
                "fecha": "2026-07-17",
                "fragmento": "Este 2 de abril entró en vigor el Decreto Ley 114/2025, que regula las asociaciones entre entidades empresariales estatales y no estatales",
            },
            {
                "url": "https://www.facebook.com/AgenciaCubanaDeNoticias/posts/%EF%B8%8F-la-gaceta-oficial-de-la-rep%C3%BAblica-de-cuba-public%C3%B3-este-viernes-los-decreto-ley/3721804957918656/",
                "tipo_fuente": "Decreto-Ley",
                "fecha": "2026-07-17",
                "fragmento": "El Consejo de Estado aprobó el Decreto-Ley 114/2025 \"De la asociación entre entidades empresariales estatales y no estatales\"",
            },
        ],
    },
    177: {
        "estado": "reglamentada",
        "fecha_ultimo_cambio": "2026-07-17",
        "ente_rector": "",
        "evidencia": [
            {
                "url": "https://www.gacetaoficial.gob.cu/es/decreto-150-de-2026-de-consejo-de-ministros",
                "tipo_fuente": "Gaceta Oficial",
                "fecha": "2026-07-17",
                "fragmento": "Procedimiento para otorgar la condición migratoria de inversores y de negocios de los ciudadanos cubanos residentes en el exterior.",
            },
            {
                "url": "https://www.gacetaoficial.gob.cu/es/decreto-ley-117-de-2026-de-consejo-de-estado",
                "tipo_fuente": "Decreto-Ley",
                "fecha": "2026-07-18",
                "fragmento": "De la condición migratoria de inversores y de negocios de los ciudadanos cubanos residentes en el exterior.",
            },
        ],
    },
    10: {
        "estado": "vigente",
        "fecha_ultimo_cambio": "2026-07-17",
        "ente_rector": "Ministerio de Finanzas y Precios",
        "evidencia": [
            {
                "url": "https://www.mfp.gob.cu/noticia/926",
                "tipo_fuente": "Gaceta Oficial",
                "fecha": "2026-07-17",
                "fragmento": "El informe de liquidación critica y exige revisar progresivamente la asignación de casi 2,000 millones de pesos para financiar pérdidas de empresas estatales.",
            },
        ],
    },
    125: {
        "estado": "vigente",
        "fecha_ultimo_cambio": "2026-07-17",
        "ente_rector": "Ministerio del Comercio Exterior y la Inversión Extranjera (MINCEX)",
        "evidencia": [
            {
                "url": "https://www.granma.cu/cuba/2026-07-09/nuevas-regulaciones-agilizan-y-perfeccionan-la-inversion-extranjera-en-cuba-09-07-2026-20-07-10",
                "tipo_fuente": "Gaceta Oficial",
                "fecha": "2026-07-17",
                "fragmento": "Decreto 153, modificativo del Decreto 325 (Reglamento de la Ley de Inversión Extranjera): reduce a 7 días hábiles el plazo de la Comisión de Evaluación de Negocios y permite que MINCEX apruebe directamente cambios de capital en 15 días.",
            },
            {
                "url": "https://www.gacetaoficial.gob.cu/sites/default/files/goc-2026-o57.pdf",
                "tipo_fuente": "Gaceta Oficial",
                "fecha": "2026-08-08",
                "fragmento": "Gaceta No. 57 Ordinaria de 2026 (fuente primaria). Decreto 153/2026, modificativo del Decreto 325 'Reglamento de la Ley de la Inversión Extranjera': reduce a 7 días hábiles el plazo de la Comisión de Evaluación de Negocios y fija las bases metodológicas del Plan de Negocio. Resoluciones 78/2026 y 79/2026 del MINCEX.",
            },
        ],
    },
    27: {
        "estado": "reglamentada",
        "fecha_ultimo_cambio": "2026-07-30",
        "ente_rector": "Instituto Nacional de Actores Económicos No Estatales",
        "evidencia": [
            {
                "url": "http://media.cubadebate.cu/wp-content/uploads/2026/07/goc-2026-o62.pdf",
                "tipo_fuente": "Gaceta Oficial",
                "fecha": "2026-07-30",
                "fragmento": "Art. 3.1: Los actores económicos no estatales pueden ejercer cualquier actividad económica lícita, excepto las identificadas como no autorizadas o condicionadas en el Anexo Único (79 numerales, 4 categorías: proh. absoluta / no autorizada a no estatales / no autorizada solo a cuentapropistas / autorizable o condicionada). Deroga el Decreto 107/2024. Disposición Final Cuarta: entra en vigor a los 7 días de publicado (28/7/2026 → 4/8/2026).",
            },
        ],
    },
    2: {
        "estado": "vigente",
        "fecha_ultimo_cambio": "2026-08-01",
        "ente_rector": "Ministerio de Finanzas y Precios (MFP)",
        "evidencia": [
            {
                "url": "https://www.mfp.gob.cu/ficheros/publicaciones/P-GOC[153-2026].pdf",
                "tipo_fuente": "Gaceta Oficial",
                "fecha": "2026-08-01",
                "fragmento": "Decreto 156/2026 modifica el Decreto 24: los precios y tarifas del Anexo Único que antes fijaba el Consejo de Ministros por Acuerdo ahora se establecen por Resolución del Ministro de Finanzas y Precios. Entra en vigor desde su publicación (16/7/2026). Resoluciones 155/2026 y 156/2026, mismo día, ya aplican el mecanismo: fijan precio minorista de gas licuado (35.00 CUP/Kg) y gas manufacturado (4.97 CUP/M3).",
            },
        ],
    },
}
