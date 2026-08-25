"""Servidor MCP de solo lectura sobre el directorio de datos de CEMIS (cemis.io).

Expone empresas, oportunidades de negocio y transformaciones/reformas 2026
como herramientas estructuradas para que un agente de IA las consulte sin
tener que scrapear el sitio publicado.

No modifica nada: reutiliza cemis_core (la capa de datos y matching
compartida con el generador del sitio) más los módulos de datos puros
(data.py, oportunidades_data.py, estados_transformaciones.py) en modo
lectura. Desde 2026-08-24 ya NO importa generate.py directamente — ver
cemis_core/ y mcp_server/PRODUCTIZACION.md sección 2. Prototipo local — corre
por stdio, no se publica en ningún registry.
"""

import difflib
import os
import sys
import unicodedata
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from data import TRANSFORMACIONES, EJES  # noqa: E402
from estados_transformaciones import ESTADOS_TRANSFORMACIONES  # noqa: E402
from oportunidades_data import OPORTUNIDADES  # noqa: E402
from cemis_core.ambito_transformaciones import AMBITO_TRANSFORMACIONES  # noqa: E402
from cemis_core.empresas import load_empresas  # noqa: E402
from cemis_core.matching import (  # noqa: E402
    EMPRESA_SECTOR_KEYWORDS,
    _SECTOR_KEYWORD_PATTERNS,
    _OPP_DEMANDA_RANK,
    empresa_oportunidades_relacionadas,
    empresa_transformaciones_relacionadas,
    OPP_TARGET_LABELS,
)

from mcp.server.mcpserver import MCPServer

# ---------------------------------------------------------------------------
# Índices en memoria (se construyen una sola vez al arrancar el proceso)
# ---------------------------------------------------------------------------

TRANSFORMACIONES_POR_NUM = {t["num"]: t for t in TRANSFORMACIONES}


def _empresas():
    """load_empresas() ya filtra por estado=='aprobado' (ver generate.py)."""
    return load_empresas()


def _sectores_validos():
    return sorted({e["sector"] for e in _empresas()})


def _sectores_reconocidos():
    """Unión de sectores con empresas reales + claves de EMPRESA_SECTOR_KEYWORDS
    (generate.py). Existen sectores en la taxonomía de matching de reformas que
    hoy no tienen ninguna empresa asignada (ej. "Finanzas y servicios
    financieros") — impacto_de_reforma() puede devolverlos perfectamente en
    sectores_afectados, así que buscar_empresas()/oportunidades_por_sector() no
    deben tratarlos como "sector inválido" (typo) solo porque el directorio
    todavía no tiene ninguna empresa ahí. Esta es la fuente única de "sector
    reconocido por el sistema" — ver _validar_sector()."""
    return sorted(set(_sectores_validos()) | set(EMPRESA_SECTOR_KEYWORDS.keys()))


def _provincias_validas():
    return sorted({e["provincia"] for e in _empresas()})


def _strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _norm(s):
    return _strip_accents(s or "").lower().strip()


def _transformacion_haystack(t):
    """Sin tildes: _SECTOR_KEYWORD_PATTERNS (generate.py) ya compila sus keywords
    sin acentos (fix 2026-08-23), así que el haystack debe normalizarse igual
    o keywords como "turis" nunca matchean texto como "turística"."""
    texto = (t["sector"] + " " + t["titulo"] + " " + " ".join(t["keywords"])).lower()
    return _strip_accents(texto)


def _oportunidad_haystack(o):
    t = TRANSFORMACIONES_POR_NUM.get(o.get("transformacion_num"))
    t_texto = _transformacion_haystack(t) if t else ""
    texto = (t_texto + " " + o["titulo"] + " " + o.get("descripcion", "")).lower()
    return _strip_accents(texto)


# Normaliza las variantes de formato del campo `tipo` de empresas_data.json a
# los 4 valores de TIPO_EMPRESA_VALIDOS (ambito_transformaciones.py). Un tipo
# no listado acá (~9% de las empresas: "Empresa cubana de capital nacional",
# ZED Mariel, "Proyecto de desarrollo local") no declara su naturaleza
# estatal/no-estatal y queda deliberadamente sin mapear — no se le inventa un
# valor solo para poder matchearlo.
TIPO_EMPRESA_NORMALIZADO = {
    "Empresa estatal": "Estatal",
    "MIPYME Estatal": "Estatal",
    "MIPYME Privada": "No estatal",
    "MIPYME": "No estatal",
    "Trabajo por cuenta propia": "No estatal",
    "Cooperativa no agropecuaria": "Cooperativa",
    "Cooperativa No Agropecuaria (CNA)": "Cooperativa",
    "Forma de inversión extranjera": "Inversión extranjera",
    "Empresa mixta (inversión extranjera)": "Inversión extranjera",
}


def _tipo_normalizado(empresa):
    return TIPO_EMPRESA_NORMALIZADO.get(empresa["tipo"])


# ---------------------------------------------------------------------------
# Resolución de entidades con sugerencias aproximadas ante error
# ---------------------------------------------------------------------------


def _validar_sector(sector):
    """Valida contra _sectores_reconocidos() (empresas reales + taxonomía de
    matching de reformas), no solo contra empresas reales — un sector puede
    ser válido y estar reconocido por el sistema aunque el directorio todavía
    no tenga ninguna empresa ahí. Usar _sector_sin_empresas() aparte para
    saber si corresponde agregar una nota de "sin empresas asignadas"."""
    sectores = _sectores_reconocidos()
    if sector in sectores:
        return sector, None
    norm_map = {_norm(s): s for s in sectores}
    if _norm(sector) in norm_map:
        return norm_map[_norm(sector)], None
    sugerencias_norm = difflib.get_close_matches(_norm(sector), list(norm_map.keys()), n=5, cutoff=0.3)
    return None, {
        "error": f"Sector '{sector}' no existe en el directorio.",
        "sugerencias": [norm_map[s] for s in sugerencias_norm],
        "sectores_validos": sectores,
    }


def _sector_sin_empresas(sector):
    """True si el sector está reconocido por el sistema (ver _validar_sector)
    pero ninguna empresa del directorio tiene ese sector asignado hoy."""
    return sector not in _sectores_validos()


def _validar_provincia(provincia):
    provincias = _provincias_validas()
    if provincia in provincias:
        return provincia, None
    norm_map = {_norm(p): p for p in provincias}
    if _norm(provincia) in norm_map:
        return norm_map[_norm(provincia)], None
    sugerencias_norm = difflib.get_close_matches(_norm(provincia), list(norm_map.keys()), n=5, cutoff=0.3)
    return None, {
        "error": f"Provincia '{provincia}' no existe en el directorio.",
        "sugerencias": [norm_map[s] for s in sugerencias_norm],
        "provincias_validas": provincias,
    }


# Alias/siglas comerciales que no aparecen en `nombre` ni `slug`, así que
# ningún fuzzy match contra esos dos campos las puede encontrar. Curado a
# mano tras auditar las 252 empresas buscando objeto_social que se
# autopresenta con una sigla al inicio ("SIGLA S.A. empresa cubana...") sin
# que esa sigla esté en el nombre oficial — solo apareció 1 caso real
# (UNECA). Se prefirió esto a ampliar el fuzzy match para buscar dentro de
# objeto_social: ese campo menciona marcas, materiales y hasta otras
# empresas de paso (ej. "AUSA" aparece en la ficha de Coral Marítima, S.A.,
# una empresa distinta) — buscar ahí generaría falsos positivos en vez de
# resolver el problema real, que es puntual y chico.
ALIAS_EMPRESA = {
    "uneca": "union-de-empresas-constructoras-caribe-sa",
}


def _find_empresa(query):
    empresas = _empresas()
    by_slug = {e["slug"]: e for e in empresas}
    if query in by_slug:
        return by_slug[query], None

    nq = _norm(query)

    alias_slug = ALIAS_EMPRESA.get(nq)
    if alias_slug and alias_slug in by_slug:
        return by_slug[alias_slug], None

    for e in empresas:
        if _norm(e["slug"]) == nq or _norm(e["nombre"]) == nq:
            return e, None

    substr = [e for e in empresas if nq in _norm(e["nombre"])]
    if len(substr) == 1:
        return substr[0], None

    candidatos_norm = {}
    for e in empresas:
        candidatos_norm[_norm(e["nombre"])] = e["slug"]
        candidatos_norm[_norm(e["slug"])] = e["slug"]
    sugerencias_norm = difflib.get_close_matches(nq, list(candidatos_norm.keys()), n=5, cutoff=0.35)
    sugerencias = {candidatos_norm[s] for s in sugerencias_norm}
    sugerencias |= {e["slug"] for e in substr}

    return None, {
        "error": f"Empresa '{query}' no encontrada (ni por slug ni por nombre).",
        "sugerencias_slug": sorted(sugerencias),
        "nota": "Si buscabas por una sigla/acrónimo que no forma parte del nombre oficial "
        "y no está en ALIAS_EMPRESA (diccionario curado, hoy solo cubre 'UNECA'), "
        "puede no aparecer aquí: probá buscar_empresas() con un filtro de sector/provincia en su lugar.",
    }


def _find_oportunidad(query):
    q = str(query).strip()
    by_id = {o["id"]: o for o in OPORTUNIDADES}
    if q in by_id:
        return by_id[q], None
    if q.lower() in by_id:
        return by_id[q.lower()], None

    nq = _norm(q)
    for o in OPORTUNIDADES:
        if _norm(o["titulo"]) == nq:
            return o, None

    substr = [o for o in OPORTUNIDADES if nq in _norm(o["titulo"])]
    if len(substr) == 1:
        return substr[0], None

    titulos_norm = {_norm(o["titulo"]): o for o in OPORTUNIDADES}
    sugerencias_norm = difflib.get_close_matches(nq, list(titulos_norm.keys()), n=5, cutoff=0.3)
    sugerencias = {titulos_norm[s]["id"]: titulos_norm[s]["titulo"] for s in sugerencias_norm}
    sugerencias.update({o["id"]: o["titulo"] for o in substr})

    return None, {
        "error": f"Oportunidad '{query}' no encontrada (ni por id ni por título).",
        "sugerencias": [{"id": i, "titulo": t} for i, t in sugerencias.items()],
    }


def _find_transformacion(query):
    q = str(query).strip()
    if q.lstrip("-").isdigit():
        num = int(q)
        t = TRANSFORMACIONES_POR_NUM.get(num)
        if t:
            return t, None
        return None, {
            "error": f"No existe la transformación número {num}.",
            "rango_valido": f"1-{len(TRANSFORMACIONES)}",
        }

    nq = _norm(q)
    for t in TRANSFORMACIONES:
        if _norm(t["titulo"]) == nq:
            return t, None

    substr = [t for t in TRANSFORMACIONES if nq in _norm(t["titulo"])]
    if len(substr) == 1:
        return substr[0], None

    titulos_norm = {_norm(t["titulo"]): t for t in TRANSFORMACIONES}
    sugerencias_norm = difflib.get_close_matches(nq, list(titulos_norm.keys()), n=5, cutoff=0.3)
    sugerencias = {titulos_norm[s]["num"]: titulos_norm[s]["titulo"] for s in sugerencias_norm}
    sugerencias.update({t["num"]: t["titulo"] for t in substr})

    return None, {
        "error": f"Transformación '{query}' no encontrada (ni por número ni por título).",
        "sugerencias": [{"num": n, "titulo": t} for n, t in sugerencias.items()],
    }


# ---------------------------------------------------------------------------
# Resúmenes (evitan volcar objetos completos con campos internos/verbosos)
# ---------------------------------------------------------------------------


def _resumen_empresa(e):
    return {
        "slug": e["slug"],
        "nombre": e["nombre"],
        "tipo": e["tipo"],
        "sector": e["sector"],
        "provincia": e["provincia"],
        "municipio": e.get("municipio") or None,
        "verificado": e["verificado"] == "si",
        "que_busca": e.get("que_busca") or [],
        "tiene_contacto_publico": bool(e.get("email_publico") or e.get("whatsapp_publico")),
    }


def _resumen_oportunidad(o):
    return {
        "id": o["id"],
        "titulo": o["titulo"],
        "tipo": o.get("tipo"),
        "mercado": o.get("mercado"),
        "demanda": o.get("demanda"),
        "feasibility": o.get("feasibility"),
        "revenue": o.get("revenue"),
        "target": o.get("target") or [],
        "target_legible": [OPP_TARGET_LABELS.get(t, t) for t in (o.get("target") or [])],
        "transformacion_num": o.get("transformacion_num"),
    }


def _resumen_transformacion(t):
    return {
        "num": t["num"],
        "eje": t["eje"],
        "eje_nombre": EJES.get(t["eje"]),
        "titulo": t["titulo"],
        "categoria": t["categoria"],
        "impacto": t["impacto"],
        "sector": t["sector"],
    }


# ---------------------------------------------------------------------------
# Servidor MCP y herramientas
# ---------------------------------------------------------------------------

app = MCPServer(
    name="cemis-directorio",
    instructions=(
        "Consulta de solo lectura sobre el directorio de datos de CEMIS (cemis.io): "
        "empresas cubanas registradas, oportunidades de negocio derivadas de las reformas "
        "económicas de 2026, y las propias transformaciones/reformas. Usá estas herramientas "
        "en vez de scrapear el sitio. Si no conocés los valores válidos de sector o provincia, "
        "llamá primero a listar_sectores()/listar_provincias()."
    ),
)


@app.tool()
def listar_sectores() -> dict:
    """Devuelve los sectores válidos para filtrar empresas, derivados de los datos reales
    del directorio (no del formulario web, que puede estar desactualizado). Usalo antes de
    llamar a buscar_empresas() u oportunidades_por_sector() con un filtro de sector."""
    sectores = _sectores_validos()
    conteo = {s: sum(1 for e in _empresas() if e["sector"] == s) for s in sectores}
    return {"total": len(sectores), "sectores": sectores, "empresas_por_sector": conteo}


@app.tool()
def listar_provincias() -> dict:
    """Devuelve las provincias válidas para filtrar empresas, derivadas de los datos reales
    del directorio. Usalo antes de llamar a buscar_empresas() con un filtro de provincia."""
    provincias = _provincias_validas()
    conteo = {p: sum(1 for e in _empresas() if e["provincia"] == p) for p in provincias}
    return {"total": len(provincias), "provincias": provincias, "empresas_por_provincia": conteo}


@app.tool()
def buscar_empresas(
    sector: Optional[str] = None,
    provincia: Optional[str] = None,
    objetivo: Optional[str] = None,
    verificada: Optional[bool] = None,
    limite: int = 50,
) -> dict:
    """Busca empresas del directorio CEMIS combinando filtros con AND. Todos son opcionales.

    - sector: uno de los valores devueltos por listar_sectores(), o un sector de la
      taxonomía de matching de reformas (ver impacto_de_reforma()) que todavía no
      tiene ninguna empresa asignada — en ese caso el resultado es una lista vacía
      con una nota explicativa, no un error.
    - provincia: una de las 16 provincias cubanas (ver listar_provincias()).
    - objetivo: coincidencia parcial contra 'que_busca' de la empresa (ej. 'inversión',
      'socio estratégico', 'distribuidor', 'exportar').
    - verificada: True para empresas con datos de contacto verificados, False para no
      verificadas, None (default) para no filtrar.
    - limite: máximo de resultados a devolver (default 50); el total real de matches
      siempre se informa en 'total_encontrado' aunque exceda el límite.

    Devuelve una ficha resumida por empresa, no el perfil completo (usá ficha_empresa()
    para eso).
    """
    empresas = _empresas()
    nota_sector = None

    if sector is not None:
        sector_valido, error = _validar_sector(sector)
        if error:
            return error
        sector = sector_valido
        if _sector_sin_empresas(sector):
            nota_sector = (
                f"'{sector}' es un sector reconocido (aparece en la taxonomía de matching "
                "de reformas que usa impacto_de_reforma()), pero ninguna empresa del "
                "directorio tiene ese sector asignado todavía — por eso el resultado está vacío."
            )

    if provincia is not None:
        provincia_valida, error = _validar_provincia(provincia)
        if error:
            return error
        provincia = provincia_valida

    resultado = empresas
    if sector is not None:
        resultado = [e for e in resultado if e["sector"] == sector]
    if provincia is not None:
        resultado = [e for e in resultado if e["provincia"] == provincia]
    if objetivo is not None:
        no = _norm(objetivo)
        resultado = [e for e in resultado if any(no in _norm(q) for q in (e.get("que_busca") or []))]
    if verificada is not None:
        quiere_verificada = "si" if verificada else "no"
        resultado = [e for e in resultado if e["verificado"] == quiere_verificada]

    total = len(resultado)
    return {
        "total_encontrado": total,
        "mostrando": min(total, limite),
        "filtros_aplicados": {
            "sector": sector,
            "provincia": provincia,
            "objetivo": objetivo,
            "verificada": verificada,
        },
        "empresas": [_resumen_empresa(e) for e in resultado[:limite]],
        "nota": nota_sector,
    }


@app.tool()
def ficha_empresa(slug: str) -> dict:
    """Devuelve el perfil estructurado completo de una empresa del directorio CEMIS,
    identificada por su slug (o por nombre exacto/aproximado si no sabés el slug),
    incluyendo sus oportunidades de negocio relacionadas y las transformaciones/reformas
    que la afectan. Si no se encuentra, devuelve sugerencias aproximadas."""
    e, error = _find_empresa(slug)
    if error:
        return error

    oportunidades = empresa_oportunidades_relacionadas(e, limit=10)
    curadas_ids = {o["id"] for o in OPORTUNIDADES if e["slug"] in (o.get("empresas_relacionadas") or [])}
    oportunidades_out = [
        {**_resumen_oportunidad(o), "origen": "curada" if o["id"] in curadas_ids else "automática_por_sector"}
        for o in oportunidades
    ]

    transformaciones = empresa_transformaciones_relacionadas(e, limit=10)

    return {
        "empresa": {
            "slug": e["slug"],
            "nombre": e["nombre"],
            "tipo": e["tipo"],
            "anio_fundacion": e.get("anio_fundacion"),
            "provincia": e["provincia"],
            "municipio": e.get("municipio") or None,
            "sector": e["sector"],
            "objeto_social": e.get("objeto_social"),
            "sitio_web": e.get("sitio_web") or None,
            "redes": e.get("redes") or None,
            "facebook": e.get("facebook"),
            "instagram": e.get("instagram"),
            "twitter": e.get("twitter"),
            "que_busca": e.get("que_busca") or [],
            "que_busca_detalle": e.get("que_busca_detalle") or [],
            "rango_capital": e.get("rango_capital"),
            "que_ofrece": e.get("que_ofrece"),
            "experiencia_extranjera": e.get("experiencia_extranjera"),
            "verificado": e["verificado"] == "si",
            "email_publico": e.get("email_publico"),
            "whatsapp_publico": e.get("whatsapp_publico"),
            "fecha_registro": e.get("fecha_registro"),
        },
        "oportunidades_relacionadas": oportunidades_out,
        "transformaciones_relacionadas": [_resumen_transformacion(t) for t in transformaciones],
        "url_publica": f"https://cemis.io/empresas/{e['slug']}.html",
    }


@app.tool()
def oportunidades_por_sector(sector: str) -> dict:
    """Dado un sector (ver listar_sectores(), o un sector de la taxonomía de matching
    de reformas que todavía no tiene empresas asignadas — ver impacto_de_reforma()),
    devuelve las oportunidades de negocio relevantes: primero las curadas a mano
    (vinculadas directamente a alguna empresa de ese sector), luego las encontradas
    automáticamente por coincidencia de palabras clave de sector (mismo criterio que
    usa cemis.io). Si el sector no tiene empresas asignadas hoy, 'oportunidades_curadas'
    sale vacía (no puede haber curadas sin empresas) pero las automáticas por keyword
    sí pueden aparecer, porque esas se buscan directamente en el texto de las
    oportunidades/transformaciones, no a través de las empresas."""
    sector_valido, error = _validar_sector(sector)
    if error:
        return error

    empresas_del_sector = {e["slug"] for e in _empresas() if e["sector"] == sector_valido}

    curadas, vistas = [], set()
    for o in OPORTUNIDADES:
        if empresas_del_sector & set(o.get("empresas_relacionadas") or []):
            curadas.append(o)
            vistas.add(o["id"])

    automaticas = []
    pat = _SECTOR_KEYWORD_PATTERNS.get(sector_valido)
    if pat:
        for o in OPORTUNIDADES:
            if o["id"] in vistas:
                continue
            if pat.search(_oportunidad_haystack(o)):
                automaticas.append(o)
        automaticas.sort(key=lambda o: _OPP_DEMANDA_RANK.get(o.get("demanda", ""), 3))

    if not pat:
        nota = "'Sin clasificar' no tiene palabras clave asociadas: solo se devuelven curadas."
    elif _sector_sin_empresas(sector_valido):
        nota = (
            f"'{sector_valido}' es un sector reconocido pero ninguna empresa del directorio "
            "tiene ese sector asignado todavía — por eso 'oportunidades_curadas' está vacía. "
            "Las automáticas por keyword sí pueden aparecer."
        )
    else:
        nota = None

    return {
        "sector": sector_valido,
        "oportunidades_curadas": [_resumen_oportunidad(o) for o in curadas],
        "oportunidades_automaticas_por_keyword": [_resumen_oportunidad(o) for o in automaticas],
        "nota": nota,
    }


@app.tool()
def empresas_por_oportunidad(oportunidad: str) -> dict:
    """Dado un id (ej. 'opp-001') o título (exacto o aproximado) de una oportunidad de
    negocio, devuelve las empresas del directorio CEMIS relacionadas: primero las
    curadas a mano dentro de la propia oportunidad, luego las encontradas automáticamente
    porque su sector matchea por palabra clave con el texto de la oportunidad."""
    o, error = _find_oportunidad(oportunidad)
    if error:
        return error

    empresas = {e["slug"]: e for e in _empresas()}
    curadas = [empresas[s] for s in (o.get("empresas_relacionadas") or []) if s in empresas]
    curadas_slugs = {e["slug"] for e in curadas}

    haystack = _oportunidad_haystack(o)
    automaticas = []
    for e in empresas.values():
        if e["slug"] in curadas_slugs:
            continue
        pat = _SECTOR_KEYWORD_PATTERNS.get(e["sector"])
        if pat and pat.search(haystack):
            automaticas.append(e)

    return {
        "oportunidad": _resumen_oportunidad(o),
        "empresas_curadas": [_resumen_empresa(e) for e in curadas],
        "empresas_automaticas_por_sector": [_resumen_empresa(e) for e in automaticas],
    }


@app.tool()
def impacto_de_reforma(transformacion: str) -> dict:
    """Herramienta principal: dado el número o título (exacto o aproximado) de una
    transformación/reforma de 2026, devuelve su impacto sobre el directorio CEMIS.

    El criterio de impacto varía según la naturaleza de la reforma (ver
    ambito_transformaciones.py, curado a mano transformación por transformación):
    - Reformas cuyo alcance real es un TIPO de empresa (estatal/no estatal/
      inversión extranjera/cooperativa) matchean por tipo, no por sector, y el
      resultado lo indica con "criterio_de_impacto": "tipo_de_empresa".
    - Reformas TRANSVERSALES (fiscales/cambiarias/laborales de alcance nacional,
      o que explícitamente aplican a "todos los actores económicos") devuelven
      "alcance": "transversal" con la metadata de la reforma, sin enumerar las
      252 empresas del directorio (no aporta valor).
    - Reformas que NO APLICAN a un actor económico del directorio (reforma de
      aparato de gobierno, política social para personas, deuda soberana) lo
      dicen explícitamente en vez de devolver un array vacío sin explicación.
    - El resto matchea por SECTOR de industria vía EMPRESA_SECTOR_KEYWORDS
      (mismo criterio que cemis.io, con el fix de normalización de acentos
      de 2026-08-23 — antes "turis" no matcheaba "turística").

    En todos los casos incluye oportunidades_directas (vínculo curado
    transformacion_num) y el estado de implementación regulatoria si está
    disponible (ver monitor de reformas de cemis.io)."""
    t, error = _find_transformacion(transformacion)
    if error:
        return error

    estado = ESTADOS_TRANSFORMACIONES.get(t["num"])
    oportunidades_directas = [o for o in OPORTUNIDADES if o.get("transformacion_num") == t["num"]]
    transformacion_out = {**_resumen_transformacion(t), "texto": t["texto"], "keywords": t["keywords"]}

    ambito_info = AMBITO_TRANSFORMACIONES.get(t["num"])
    ambito = ambito_info["ambito"] if ambito_info else None

    if ambito == "tipo_entidad":
        tipos = ambito_info["tipo_empresa"]
        empresas_afectadas = [e for e in _empresas() if _tipo_normalizado(e) in tipos]
        return {
            "transformacion": transformacion_out,
            "estado_regulatorio": estado,
            "criterio_de_impacto": "tipo_de_empresa",
            "tipo_empresa_afectado": tipos,
            "nota_clasificacion": ambito_info["nota"],
            "empresas_afectadas": {
                "total": len(empresas_afectadas),
                "muestra": [_resumen_empresa(e) for e in empresas_afectadas[:30]],
            },
            "oportunidades_directas": [_resumen_oportunidad(o) for o in oportunidades_directas],
        }

    if ambito == "transversal":
        return {
            "transformacion": transformacion_out,
            "estado_regulatorio": estado,
            "alcance": "transversal",
            "nota_clasificacion": ambito_info["nota"],
            "oportunidades_directas": [_resumen_oportunidad(o) for o in oportunidades_directas],
        }

    if ambito == "no_aplica_empresas":
        return {
            "transformacion": transformacion_out,
            "estado_regulatorio": estado,
            "alcance": "no_aplica_empresas",
            "mensaje": "Esta reforma no tiene un impacto directo mapeable a empresas del "
            "directorio CEMIS: no regula a un actor económico específico (es reforma de "
            "aparato de gobierno, política social para personas, o de alcance macro/soberano).",
            "nota_clasificacion": ambito_info["nota"],
            "oportunidades_directas": [_resumen_oportunidad(o) for o in oportunidades_directas],
        }

    # sin_clasificar, o la transformación no está en el archivo curado (ya tiene
    # sector propio vía EMPRESA_SECTOR_KEYWORDS): comportamiento por sector.
    haystack = _transformacion_haystack(t)
    sectores_afectados = [s for s, pat in _SECTOR_KEYWORD_PATTERNS.items() if pat.search(haystack)]

    empresas = _empresas()
    empresas_afectadas = [e for e in empresas if e["sector"] in sectores_afectados]

    ids_directas = {o["id"] for o in oportunidades_directas}
    oportunidades_ecosistema, vistas_eco = [], set()
    for sector in sectores_afectados:
        pat = _SECTOR_KEYWORD_PATTERNS.get(sector)
        if not pat:
            continue
        for o in OPORTUNIDADES:
            if o["id"] in ids_directas or o["id"] in vistas_eco:
                continue
            if pat.search(_oportunidad_haystack(o)):
                oportunidades_ecosistema.append(o)
                vistas_eco.add(o["id"])
    oportunidades_ecosistema.sort(key=lambda o: _OPP_DEMANDA_RANK.get(o.get("demanda", ""), 3))

    resultado = {
        "transformacion": transformacion_out,
        "estado_regulatorio": estado,
        "criterio_de_impacto": "sector",
        "sectores_afectados": sectores_afectados,
        "empresas_afectadas": {
            "total": len(empresas_afectadas),
            "muestra": [_resumen_empresa(e) for e in empresas_afectadas[:30]],
        },
        "oportunidades_directas": [_resumen_oportunidad(o) for o in oportunidades_directas],
        "oportunidades_ecosistema_sectorial": [_resumen_oportunidad(o) for o in oportunidades_ecosistema[:20]],
    }
    if ambito == "sin_clasificar":
        resultado["ambito_clasificacion"] = "sin_clasificar"
        resultado["nota_clasificacion"] = ambito_info["nota"]
    return resultado


if __name__ == "__main__":
    # Mismo server.py para los dos modos — ninguna tool cambia entre uno y
    # otro, solo el transporte. Default "stdio" para uso local (Claude
    # Desktop/Code apuntando directo a este archivo, como en el prototipo
    # original); "streamable-http" para el container público (mcp.cemis.io).
    transport = os.environ.get("MCP_TRANSPORT", "stdio")
    if transport == "streamable-http":
        import uvicorn
        from starlette.middleware.cors import CORSMiddleware

        host = os.environ.get("MCP_HOST", "0.0.0.0")
        port = int(os.environ.get("MCP_PORT", "8000"))
        # No usamos app.run(transport="streamable-http", ...) directo porque
        # necesitamos agregar CORS: varios clientes (ChatGPT, navegadores)
        # hacen un preflight OPTIONS antes del POST real, y sin
        # CORSMiddleware Starlette devuelve 405 en OPTIONS — confirmado en
        # los logs de producción antes de este fix. Datos 100% públicos y
        # de solo lectura, así que allow_origins="*" es apropiado (no hay
        # cookies/credenciales que proteger).
        starlette_app = app.streamable_http_app(host=host, stateless_http=True)
        starlette_app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["*"],
        )
        uvicorn.run(starlette_app, host=host, port=port)
    elif transport == "stdio":
        app.run(transport="stdio")
    else:
        raise ValueError(f"MCP_TRANSPORT desconocido: {transport!r} (esperado 'stdio' o 'streamable-http')")
