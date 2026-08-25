"""
ambito_transformaciones.py — Clasificación curada del alcance real de las
transformaciones de data.py que NO matchean ningún sector vía
EMPRESA_SECTOR_KEYWORDS (generate.py).

Contexto: `impacto_de_reforma()` (mcp_server/server.py) encadena
transformación → sectores afectados → empresas → oportunidades usando
EMPRESA_SECTOR_KEYWORDS, un diccionario pensado para sectores de industria
(Agroalimentario, Turismo, etc.). Pero buena parte de las reformas de 2026
no son de industria: son de tipo de entidad (estatal vs. no estatal vs.
inversión extranjera), transversales a toda la economía, o directamente no
aplican a un actor económico del directorio (reforma de gobierno, política
social para personas). Sin este archivo, esas transformaciones devuelven
`sectores_afectados: []` de forma silenciosa e indistinguible entre "no
tiene impacto real" y "el matching por sector no es la dimensión correcta".

Se puebla a mano, transformación por transformación, leyendo el texto real
de data.py (incluido el campo `keywords`, que a veces confirma explícitamente
lo que el `texto` prosa no dice — ver notas de los números 6, 7 y 132). No
se fuerza una clasificación cuando el texto no la sostiene: esos casos
quedan en `ambito="sin_clasificar"` con la razón de la ambigüedad, en vez de
adivinar.

Solo contiene las transformaciones que NO matchean sector (73 de 178, tras
dos correcciones en generate.py del 2026-08-23: el fix de acentos — antes
eran 77, #134 y #144 matcheaban "Turismo y hospitalidad" pero el keyword sin
tilde "turis" nunca alcanzaba "turístico"/"turística" — y el agregado de
keywords de seguros a "Finanzas y servicios financieros" — #160 y #162
salieron de acá porque ya tienen sector real; ver [[ambito_transformaciones_fix]]).
Una transformación que sí tiene sector por EMPRESA_SECTOR_KEYWORDS no
necesita entrada acá.

Valores de `ambito`:
  - "tipo_entidad": el alcance real está definido por el tipo de empresa
    (ver `tipo_empresa`), no por sector de industria.
  - "transversal": aplica a todos los tipos y sectores por igual (reforma
    fiscal/cambiaria/laboral de alcance nacional, o el propio texto nombra
    explícitamente "todos los actores económicos"/"estatales y privados").
  - "no_aplica_empresas": la reforma es de aparato de gobierno, política
    social para personas, o deuda/macro soberana — no hay un actor
    económico del directorio al que mapear un impacto directo.
  - "sin_clasificar": genuinamente ambiguo con el texto disponible, o el
    concepto no tiene representación en las dimensiones actuales (sector,
    tipo de empresa) sin forzar un falso positivo. No adivinar más allá de
    lo que dice `nota`.

`tipo_empresa` (solo cuando ambito == "tipo_entidad") usa 4 valores
normalizados, que agrupan las variantes de formato del campo `tipo` en
empresas_data.json (ver mcp_server/server.py, TIPO_EMPRESA_NORMALIZADO):
  - "Estatal": Empresa estatal, MIPYME Estatal.
  - "No estatal": MIPYME Privada, MIPYME, Trabajo por cuenta propia.
  - "Cooperativa": Cooperativa no agropecuaria (y su variante "(CNA)").
  - "Inversión extranjera": Forma de inversión extranjera, Empresa mixta.
  ~9% de las empresas (Empresa cubana de capital nacional, ZED Mariel,
  Proyecto de desarrollo local) no declaran su naturaleza en `tipo` y
  quedan fuera de este matching a propósito — no se les inventa un valor.

No es fuente de verdad regulatoria (eso es estados_transformaciones.py) ni
de contenido de la transformación (eso es data.py) — es una capa de
clasificación derivada, pensada para que impacto_de_reforma() sepa qué
pregunta hacerle a los datos en cada caso.
"""

AMBITOS_VALIDOS = [
    "tipo_entidad",
    "transversal",
    "no_aplica_empresas",
    "sin_clasificar",
]

TIPO_EMPRESA_VALIDOS = [
    "Estatal",
    "No estatal",
    "Cooperativa",
    "Inversión extranjera",
]

AMBITO_TRANSFORMACIONES = {
    1: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'Texto: "sistema empresarial estatal", "empresa estatal socialista".',
    },
    2: {
        "ambito": 'transversal',
        "nota": 'Texto: "el sistema empresarial" en general, sin distinción de tipo — política de precios aplica a cualquier actor que fije precios.',
    },
    3: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'OSDE es una estructura exclusiva del sistema empresarial estatal.',
    },
    4: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'OSDE facultada para crear "empresas y mipyme estatales" (keywords incluye "mipyme estatal").',
    },
    5: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'Texto explícito: "empresas estatales locales".',
    },
    6: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'keywords de data.py incluye "empresa estatal" explícitamente (confirmado, no solo inferido).',
    },
    7: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'Juntas de Gobierno = órganos de gobierno corporativo de OSDE; keywords incluye "empresa estatal" explícitamente (confirmado).',
    },
    8: {
        "ambito": 'transversal',
        "nota": 'Texto: "estructuras empresariales que participan en cadenas de suministros", sin restricción de tipo.',
    },
    11: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'Texto explícito: "sistema empresarial estatal".',
    },
    14: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'Texto explícito: "Activos Empresariales Estatales".',
    },
    15: {
        "ambito": 'transversal',
        "nota": 'Texto: "sistema empresarial" genérico, sin distinción de tipo.',
    },
    16: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'Texto explícito: "sector estatal".',
    },
    17: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'Sujeto principal "empresas estatales" transformándose en sociedad por acciones (mención secundaria a compradores no estatales).',
    },
    19: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: "formas de gestión no estatal".',
    },
    20: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: "empresas privadas".',
    },
    21: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: "empresa privada".',
    },
    22: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: "empresas privadas".',
    },
    23: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: "empresa privada".',
    },
    24: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal', 'Cooperativa'],
        "nota": 'Texto explícito: "empresas privadas o cooperativas".',
    },
    26: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: "formas de gestión no estatal".',
    },
    27: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: "actores económicos no estatales".',
    },
    30: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "con la participación de todos los actores".',
    },
    31: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "todas las empresas, tanto estatales como privadas".',
    },
    32: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Declaración de principio sobre propiedad social, no una regla operativa sobre un tipo de empresa.',
    },
    35: {
        "ambito": 'sin_clasificar',
        "nota": 'Programa de inversión para diáspora: el target son personas/individuos residentes en el exterior, no un tipo de empresa ya existente en el directorio.',
    },
    36: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Principio general de derecho de propiedad sobre "personas jurídicas y naturales", no accionable contra un tipo de empresa específico.',
    },
    37: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "señales de política para todos los actores económicos".',
    },
    39: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Herramienta de diagnóstico macroeconómico nacional (balances agroalimentarios, divisas, energéticos), no una acción sobre una empresa.',
    },
    41: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Reforma del aparato de gobierno central, no del sistema empresarial.',
    },
    42: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Reforma de administraciones provinciales/municipales (gobierno), no de empresas.',
    },
    43: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Transferencia de competencias de gobierno a municipios, no una regla sobre empresas.',
    },
    44: {
        "ambito": 'sin_clasificar',
        "nota": 'Proceso de aprobación municipal de inversiones: toca inversión de cualquier tipo de actor pero es un trámite de gobierno, ambiguo entre transversal y no_aplica_empresas.',
    },
    46: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "sistema empresarial (estatal, privado y cooperativo)".',
    },
    48: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Mecanismos de recaudación de gobierno municipal, no una acción sobre empresas.',
    },
    50: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "formas de gestión estatales y no estatales".',
    },
    51: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Gobernanza municipal (asociación entre municipios), no involucra empresas.',
    },
    63: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Plataforma de gestión de ayudas sociales para personas en vulnerabilidad, no involucra empresas.',
    },
    64: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "todos los actores económicos (estatales y privados nacionales y extranjeros)".',
    },
    65: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Trabajo social municipal para personas, no involucra empresas.',
    },
    66: {
        "ambito": 'sin_clasificar',
        "nota": 'Dotación de activos a personas vulnerables para futuras actividades no estatales: el target son personas, no empresas ya existentes (podría eventualmente generar nuevas TCP pero no hay forma de identificarlas hoy).',
    },
    70: {
        "ambito": 'transversal',
        "nota": 'Reforma fiscal/de subsidios de alcance nacional, afecta a toda la economía por igual.',
    },
    71: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Fondo de protección social para personas, no involucra empresas.',
    },
    72: {
        "ambito": 'no_aplica_empresas',
        "nota": '"Sector presupuestado" (ministerios, escuelas, hospitales financiados por presupuesto estatal) es distinto de "Empresa estatal" en empresas_data.json (empresas estatales autofinanciadas). Ninguna de las 19 empresas tipo "Empresa estatal" del directorio es una entidad presupuestada — revisado en punto 1, se sacó de Grupo A.',
    },
    73: {
        "ambito": 'transversal',
        "nota": 'Política salarial/de pensiones de alcance nacional (laboral universal).',
    },
    74: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "sectores estatal y no estatal" contribuyendo al régimen de pensiones.',
    },
    77: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Programa social para jóvenes desvinculados, no involucra empresas.',
    },
    78: {
        "ambito": 'transversal',
        "nota": 'Texto: "empleadores" en general + sindicato, sin restricción de tipo.',
    },
    80: {
        "ambito": 'transversal',
        "nota": 'Texto: "empleador" genérico, sin restricción de tipo.',
    },
    82: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "todos los actores económicos".',
    },
    83: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: trabajadores contratados por TCP (trabajo por cuenta propia).',
    },
    85: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Inversión extranjera'],
        "nota": 'Texto explícito: "negocios con capital extranjero".',
    },
    93: {
        "ambito": 'sin_clasificar',
        "nota": 'Nueva figura financiera ("agente de pago de última milla") conceptualmente cercana a Finanzas y servicios financieros pero sin keyword ni tipo de empresa que la represente hoy.',
    },
    95: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Estrategia de deuda externa soberana, no involucra empresas del directorio.',
    },
    99: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal'],
        "nota": 'Texto explícito: licencias de casas de cambio a "actores económicos no estatales" (la subasta de divisas en sí es más amplia, pero la apertura de licencias que crea el nuevo tipo de negocio es específicamente no estatal).',
    },
    100: {
        "ambito": 'transversal',
        "nota": 'Política monetaria/cambiaria macro, aplica a toda la economía (aunque el texto detalla segmentos específicos de implementación).',
    },
    102: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "todos los actores económicos".',
    },
    107: {
        "ambito": 'transversal',
        "nota": 'Reforma fiscal general del Impuesto sobre Utilidades, aplica a cualquier empresa que lo pague.',
    },
    117: {
        "ambito": 'transversal',
        "nota": 'Texto explícito: "de manera general" para todas las empresas.',
    },
    119: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['No estatal', 'Cooperativa', 'Inversión extranjera'],
        "nota": 'Texto explícito: "empresas privadas y cooperativas" + inversión extranjera.',
    },
    120: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Inversión extranjera'],
        "nota": 'Texto explícito: "para la inversión extranjera".',
    },
    124: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Inversión extranjera'],
        "nota": 'Texto explícito: "la inversión extranjera".',
    },
    125: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Inversión extranjera'],
        "nota": 'Texto explícito: "aprobación de la inversión extranjera" (aunque también se extiende a "todos los procesos permisológicos del país", el sujeto nombrado es inversión extranjera).',
    },
    127: {
        "ambito": 'sin_clasificar',
        "nota": 'Definido por actividad económica (exportación), una dimensión que no es ni tipo de empresa ni sector industria — cualquier empresa exportadora de cualquier sector/tipo podría verse afectada.',
    },
    130: {
        "ambito": 'sin_clasificar',
        "nota": 'Sujeto vago ("instituciones") — no se puede determinar con el texto disponible qué tipo de entidad aplica.',
    },
    131: {
        "ambito": 'transversal',
        "nota": 'Texto: "operaciones interempresariales" — entre cualquier tipo de empresa.',
    },
    132: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Estatal'],
        "nota": 'keywords de data.py incluye "empresa estatal" explícitamente (confirmado). "Autofinanciamiento en divisas" es mecanismo histórico de empresas estatales.',
    },
    145: {
        "ambito": 'sin_clasificar',
        "nota": 'Revisado en punto 1: son marcas/franquicias estatales específicas (Habanos, Tropicana, Bodeguita, Floridita) — confirmado que NINGUNA de las 19 empresas tipo "Empresa estatal" del directorio es una de estas marcas ni una entidad relacionada (son empresas de informática, construcción, investigación). Forzar tipo_empresa=["Estatal"] generaría falsos positivos (matchearía empresas irrelevantes). Se sacó de Grupo A.',
    },
    151: {
        "ambito": 'tipo_entidad',
        "tipo_empresa": ['Inversión extranjera'],
        "nota": 'Texto explícito: "entidades extranjeras radicadas en el país", sucursales del Decreto 32.',
    },
    157: {
        "ambito": 'sin_clasificar',
        "nota": 'Revisado en punto 1: es sobre el sistema de distribución/racionamiento estatal (bodegas, libreta de abastecimiento) — ninguna empresa tipo "Empresa estatal" del directorio es una entidad de distribución minorista estatal. Forzar tipo_empresa=["Estatal"] generaría falsos positivos. Se sacó de Grupo A.',
    },
    173: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Sistema estadístico nacional (gobierno), no involucra empresas.',
    },
    176: {
        "ambito": 'no_aplica_empresas',
        "nota": 'Grupo de trabajo de control e inspección interinstitucional (gobierno), no involucra empresas.',
    },
    177: {
        "ambito": 'sin_clasificar',
        "nota": 'Condición migratoria para inversores/negocios de la diáspora: target son personas/estatus migratorio, no un tipo de empresa ya existente (cercano conceptualmente a "Inversión extranjera" pero no es una empresa registrada).',
    },
    178: {
        "ambito": 'transversal',
        "nota": 'Texto explícito (el propio título): "entre entidades empresariales estatales y no estatales".',
    },
}
