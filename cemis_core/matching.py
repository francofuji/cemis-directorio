"""cemis_core.matching — keywords de sector y funciones de matching entre
empresas, oportunidades de negocio y transformaciones/reformas. Extraído de
generate.py (2026-08-24), sin cambios de lógica — ver mcp_server/PRODUCTIZACION.md
sección 2.

Usado tanto por generate.py (para armar las secciones "oportunidades
relacionadas"/"transformaciones relacionadas" de cada ficha de empresa en el
sitio) como por mcp_server/server.py (para las mismas relaciones, expuestas
como tools de MCP)."""

import re
import unicodedata

from data import TRANSFORMACIONES

try:
    from oportunidades_data import OPORTUNIDADES
    _HAS_OPP_DATA = len(OPORTUNIDADES) > 0
except (ImportError, Exception):
    OPORTUNIDADES = []
    _HAS_OPP_DATA = False


EMPRESA_SECTOR_KEYWORDS = {
    # "agr" se sacó porque matcheaba como prefijo de palabras sin relación
    # (valor "agr"egado/"agr"egación → falsos positivos con oportunidades de IVA).
    # "agro" sí es seguro: en el corpus solo aparece como agro/agropecuari*/
    # agroturismo/agroquímic*, todas términos del sector.
    "Agroalimentario": ["agro", "aliment", "agropecuari", "agrícola", "agricola", "agricultura", "agraria"],
    "Energía y renovables": ["energ"],
    "Turismo y hospitalidad": ["turis"],
    "TICs y economía digital": ["digital", "tecnolog", "inteligencia artificial", "informátic", "informatic"],
    "Construcción e inmobiliario": ["inmobiliari", "construcci", "vivienda"],
    "Industria y manufactura": ["industria", "manufactur"],
    # "seguro"/"seguros" sueltos NO se usan: en español son también adjetivo
    # ("servicios seguros y accesibles" — ver SOSATELIB, contable/teneduría de
    # libros, nada que ver con seguros) y darían falsos positivos. Se usan
    # frases compuestas sin ambigüedad, tomadas de keywords reales de
    # transformaciones de seguros en data.py (#159-162).
    "Finanzas y servicios financieros": ["financ", "bancari", "banco", "aseguradora", "póliza", "poliza",
        "seguro de vida", "seguro de responsabilidad civil", "seguro obligatorio", "seguros privados"],
    "Transporte y logística": ["transport", "logístic", "logistic"],
    "Salud y bienestar": ["salud"],
    "Educación y formación": ["educaci", "formaci"],
    "Cultura e industrias creativas": ["cultur"],
    "Comercio y retail": ["comercio", "retail", "gastronom"],
    # Sector muy heterogéneo (consultoría, legal, contable, informática,
    # ingeniería, RRHH) — se usa una sola lista amplia en vez de subcategorías
    # porque el matching ya es por OR de keywords, no por sub-sector real.
    "Servicios profesionales": ["consultor", "consultoría", "consultoria", "asesor", "asesoría", "asesoria",
        "jurídic", "juridic", "legal", "notari", "contable", "contabilidad", "auditor", "tributari",
        "gestoría", "gestoria", "tecnológ", "tecnolog", "software", "ingenier", "recursos humanos",
        "nómina", "nomina"],
    # "electrónic"/"electronic" se sacaron: en el corpus solo matcheaban la frase
    # genérica "pago(s)/factura electrónico(a)" (fintech), no hardware/electrónica.
    "Servicios técnicos": ["mantenimiento", "reparaci", "instalaci", "eléctric",
        "refrigeraci", "climatiz", "telecomunicaci", "taller"],
    "Medio ambiente y reciclaje": ["ambient", "reciclaj", "residuos", "ecológic", "ecologic",
        "paisajis", "jardin", "forestal"],
    # "Sin clasificar" queda deliberadamente sin keywords: son ~20 empresas sin
    # sector real asignado (construcción, apicultura, lavandería, contable...),
    # forzar keywords ahí produciría matches arbitrarios. Mejor esperar a que se
    # les asigne un sector real que forzar cobertura.
}


def _strip_accents(text):
    """Quita tildes/diacríticos (á→a, í→i, ...) para que el matching de keywords
    no dependa de que el texto real use la misma acentuación que la keyword.
    Antes, keywords sin tilde como "turis" no matcheaban variantes acentuadas
    como "turística"/"turístico" (y viceversa con keywords acentuadas como
    "eléctric" contra texto sin tilde) — bug detectado auditando el diccionario
    completo, no solo el caso de turismo."""
    return unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode("ascii")


def _sector_keyword_pattern(kws):
    """Regex con \\b para evitar que una keyword matchee como substring dentro
    de otra palabra no relacionada (ej.: "formaci" dentro de "transformación",
    "cultur" dentro de "agricultura", "construcci" dentro de "reconstrucción").
    Las keywords se normalizan sin tildes; quien llama a .search() debe pasar
    el haystack también normalizado con _strip_accents() (ver empresa_
    transformaciones_relacionadas y empresa_oportunidades_relacionadas)."""
    kws_norm = [_strip_accents(k) for k in kws]
    return re.compile(r'\b(?:' + '|'.join(re.escape(k) for k in kws_norm) + r')', re.IGNORECASE)


_SECTOR_KEYWORD_PATTERNS = {s: _sector_keyword_pattern(kws) for s, kws in EMPRESA_SECTOR_KEYWORDS.items()}


def empresa_transformaciones_relacionadas(empresa, limit=3):
    """Transformaciones (data.py) cuyo sector/título/keywords matchean el sector
    de la empresa. Antes se mostraban bajo el rótulo (incorrecto) "Oportunidades
    en el sector X" — ver empresa_oportunidades_relacionadas() para las
    oportunidades reales de oportunidades_data.py."""
    pat = _SECTOR_KEYWORD_PATTERNS.get(empresa["sector"])
    if not pat:
        return []
    out = []
    for t in TRANSFORMACIONES:
        if not t.get("oportunidad"):
            continue
        haystack = _strip_accents((t["sector"] + " " + t["titulo"] + " " + " ".join(t["keywords"])).lower())
        if pat.search(haystack):
            out.append(t)
        if len(out) >= limit:
            break
    return out


_TRANSFORMACION_BY_NUM = {t["num"]: t for t in TRANSFORMACIONES}

_OPP_DEMANDA_RANK = {"muy_alta": 0, "alto": 0, "alta": 1, "medio": 1, "media": 2, "bajo": 2}


def empresa_oportunidades_relacionadas(empresa, limit=4):
    """Oportunidades reales (oportunidades_data.py) asociadas a esta empresa.

    Prioriza las curadas a mano (campo `empresas_relacionadas` en la propia
    oportunidad, ver [[empresas_mep_import]]) y completa con match automático
    por palabra clave de sector contra la transformación de origen y el propio
    texto de la oportunidad — mismo diccionario EMPRESA_SECTOR_KEYWORDS que usa
    empresa_transformaciones_relacionadas(). Si hay más matches por sector que
    el límite, se ordenan por nivel de demanda antes de recortar.
    """
    if not _HAS_OPP_DATA:
        return []
    slug = empresa["slug"]
    curated, seen = [], set()

    for o in OPORTUNIDADES:
        if slug in (o.get("empresas_relacionadas") or []):
            curated.append(o)
            seen.add(o["id"])

    pat = _SECTOR_KEYWORD_PATTERNS.get(empresa["sector"])
    matched = []
    if pat:
        for o in OPORTUNIDADES:
            if o["id"] in seen:
                continue
            t = _TRANSFORMACION_BY_NUM.get(o["transformacion_num"])
            t_texto = (t["sector"] + " " + t["titulo"] + " " + " ".join(t["keywords"])) if t else ""
            haystack = _strip_accents((t_texto + " " + o["titulo"] + " " + o.get("descripcion", "")).lower())
            if pat.search(haystack):
                matched.append(o)

    matched.sort(key=lambda o: _OPP_DEMANDA_RANK.get(o.get("demanda", ""), 3))
    return (curated + matched)[:limit]


OPP_TARGET_LABELS = {
    "empresa_estatal": "Empresas estatales", "mipyme": "Mipymes", "inversor": "Inversores",
    "holding": "Holdings / OSDE", "diaspora": "Diáspora cubana", "consumidor": "Consumidor final",
    "gobierno": "Gobierno / sector público", "cooperativa": "Cooperativas",
    "sociedad_anonima": "Sociedades anónimas",
    "ONG": "ONGs", "aseguradora": "Aseguradoras", "banco": "Bancos",
    "comprador_internacional": "Compradores internacionales", "conductor": "Conductores",
    "conductor_ve": "Conductores de vehículos eléctricos", "cubano_viajero": "Cubanos viajeros",
    "emprendedor": "Emprendedores", "empresa": "Empresas", "empresa_cubana": "Empresas cubanas",
    "empresa_exportadora": "Empresas exportadoras", "empresa_extranjera": "Empresas extranjeras",
    "empresa_importadora": "Empresas importadoras", "empresa_mixta": "Empresas mixtas",
    "empresa_privada": "Empresas privadas", "empresa_tech": "Empresas tecnológicas",
    "empresa_turistica": "Empresas turísticas", "empresario": "Empresarios",
    "estudiante": "Estudiantes", "exportador": "Exportadores", "familia": "Familias",
    "familia_en_cuba": "Familias en Cuba", "fondo_inversion": "Fondos de inversión",
    "fondo_turismo": "Fondos de turismo", "gobierno_municipal": "Gobiernos municipales",
    "gobierno_provincial": "Gobiernos provinciales", "guia_turistico": "Guías turísticos",
    "importador_natural": "Importadores (personas naturales)",
    "industria_alimentaria": "Industria alimentaria",
    "institución_educativa": "Instituciones educativas",
    "inversor_extranjero": "Inversores extranjeros",
    "inversor_franquiciado": "Inversores franquiciados",
    "inversor_institucional": "Inversores institucionales",
    "joven_desvinculado": "Jóvenes desvinculados del estudio y el empleo",
    "organismo_internacional": "Organismos internacionales", "particular": "Particulares",
    "persona_vulnerable": "Personas en situación vulnerable", "productor": "Productores",
    "productor_agropecuario": "Productores agropecuarios", "profesional": "Profesionales",
    "restaurante": "Restaurantes", "servicentro": "Servicentros",
    "teletrabajador": "Teletrabajadores", "trabajador": "Trabajadores",
    "trabajador_cuenta_propia": "Trabajadores por cuenta propia",
    "trabajador_privado": "Trabajadores del sector privado", "turista": "Turistas",
    "turista_nautico": "Turistas náuticos", "vendedor_ambulante": "Vendedores ambulantes",
}
