"""Suite de regresión para el servidor MCP de CEMIS (mcp_server/server.py).

Codifica las verificaciones que veníamos haciendo a mano en cada sesión
(contra empresas_data.json, data.py, oportunidades_data.py, generate.py y
ambito_transformaciones.py, todos locales) para no tener que repetirlas
manualmente cada vez que se toca EMPRESA_SECTOR_KEYWORDS, ambito_transformaciones.py
o el propio server.py.

100% local — no hace ninguna llamada de red ni depende de cemis.io. Correr con:

    cd mcp_server && venv/bin/python -m pytest tests/ -v

Los conteos exactos (62 empresas en "Servicios profesionales", 20 empresas
"Estatal", etc.) están pineados al estado actual de empresas_data.json/data.py.
Si el dataset cambia de forma real (nuevas empresas importadas, nueva reforma
agregada), estos números van a necesitar actualizarse — eso es esperado, no
un bug del test: la suite está para detectar cambios de COMPORTAMIENTO del
matching, no para congelar el dataset para siempre.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import server  # noqa: E402


# ---------------------------------------------------------------------------
# 1. ficha_empresa — caso de referencia CANEC (verificado contra cemis.io
#    en múltiples rondas de deploy)
# ---------------------------------------------------------------------------


def test_ficha_empresa_canec_sector_y_oportunidades():
    r = server.ficha_empresa("consultoria-economica-canec-sa-suc-holg")
    assert "error" not in r
    assert r["empresa"]["sector"] == "Servicios profesionales"
    oportunidades_ids = [o["id"] for o in r["oportunidades_relacionadas"][:4]]
    assert oportunidades_ids == ["opp-002", "opp-006", "opp-013", "opp-001"]


# ---------------------------------------------------------------------------
# 2. ALIAS_EMPRESA — UNECA
# ---------------------------------------------------------------------------


def test_ficha_empresa_alias_uneca():
    r = server.ficha_empresa("uneca")
    assert "error" not in r
    assert r["empresa"]["slug"] == "union-de-empresas-constructoras-caribe-sa"
    assert "UNION DE EMPRESAS CONSTRUCTORAS CARIBE" in r["empresa"]["nombre"]


def test_ficha_empresa_alias_uneca_case_insensitive():
    for query in ["UNECA", "Uneca", " uneca "]:
        r = server.ficha_empresa(query)
        assert r["empresa"]["slug"] == "union-de-empresas-constructoras-caribe-sa", query


# ---------------------------------------------------------------------------
# 3. buscar_empresas — taxonomía de sector derivada de datos reales
# ---------------------------------------------------------------------------


def test_buscar_empresas_servicios_profesionales_total():
    r = server.buscar_empresas(sector="Servicios profesionales", limite=5)
    assert r["total_encontrado"] == 62
    assert len(r["empresas"]) == 5


def test_buscar_empresas_sector_invalido_da_sugerencias():
    r = server.buscar_empresas(sector="Sector Que No Existe")
    assert "error" in r
    assert isinstance(r["sugerencias"], list)


# ---------------------------------------------------------------------------
# 4-6. impacto_de_reforma — las 3 ramas nuevas de ambito_transformaciones.py
# ---------------------------------------------------------------------------


def test_impacto_de_reforma_tipo_entidad():
    r = server.impacto_de_reforma(1)
    assert r["criterio_de_impacto"] == "tipo_de_empresa"
    assert r["tipo_empresa_afectado"] == ["Estatal"]
    assert r["empresas_afectadas"]["total"] == 20
    muestra_slugs = {m["slug"] for m in r["empresas_afectadas"]["muestra"]}
    assert len(muestra_slugs) > 0
    empresas_por_slug = {e["slug"]: e for e in server._empresas()}
    assert all(server._tipo_normalizado(empresas_por_slug[slug]) == "Estatal" for slug in muestra_slugs)


def test_impacto_de_reforma_por_titulo_fuzzy_coincide_con_numero():
    r_num = server.impacto_de_reforma(1)
    r_titulo = server.impacto_de_reforma("Autonomía ampliada para empresas estatales")
    assert r_num["transformacion"]["num"] == r_titulo["transformacion"]["num"]


def test_impacto_de_reforma_transversal_no_enumera_empresas():
    r = server.impacto_de_reforma(178)
    assert r["alcance"] == "transversal"
    assert "empresas_afectadas" not in r
    assert "sectores_afectados" not in r


def test_impacto_de_reforma_no_aplica_empresas_da_mensaje_explicito():
    r = server.impacto_de_reforma(63)
    assert r["alcance"] == "no_aplica_empresas"
    assert "empresas_afectadas" not in r
    assert isinstance(r["mensaje"], str) and len(r["mensaje"]) > 20


# ---------------------------------------------------------------------------
# 7. Fix de acentos (turismo) — #134 y #144
# ---------------------------------------------------------------------------


def test_impacto_de_reforma_fix_acentos_turismo():
    for num in (134, 144):
        r = server.impacto_de_reforma(num)
        assert "Turismo y hospitalidad" in r["sectores_afectados"], num
        assert r["criterio_de_impacto"] == "sector"


# ---------------------------------------------------------------------------
# 8. Fix de "seguros" — #160/#161/#162, y que NO produzca falsos positivos
#    (SOSATELIB es contable/teneduría de libros, "seguros" ahí es adjetivo)
# ---------------------------------------------------------------------------


def test_impacto_de_reforma_fix_seguros():
    for num in (160, 162):
        r = server.impacto_de_reforma(num)
        assert "Finanzas y servicios financieros" in r["sectores_afectados"], num
    assert 160 not in server.AMBITO_TRANSFORMACIONES
    assert 162 not in server.AMBITO_TRANSFORMACIONES


def test_fix_seguros_no_produce_falso_positivo_en_sosatelib():
    r = server.ficha_empresa("sosatelib")
    assert r["empresa"]["sector"] != "Finanzas y servicios financieros"
    t_nums = {t["num"] for t in r["transformaciones_relacionadas"]}
    opp_ids = {o["id"] for o in r["oportunidades_relacionadas"]}
    assert not (t_nums & {160, 161, 162})
    assert not (opp_ids & {"opp-155", "opp-156", "opp-157", "opp-158"})


def test_finanzas_y_servicios_financieros_reconocido_pero_sin_empresas():
    """Fase C (2026-08-23): 'Finanzas y servicios financieros' es clave de
    EMPRESA_SECTOR_KEYWORDS (así que impacto_de_reforma() la devuelve en
    sectores_afectados, ver test_impacto_de_reforma_fix_seguros) pero ninguna
    empresa real tiene ese sector todavía. Antes de este fix, buscar_empresas()/
    oportunidades_por_sector() la rechazaban como "sector inválido" — mismo
    string, dos respuestas contradictorias entre tools. Ahora _validar_sector()
    la reconoce como válida (sector real de la taxonomía, no un typo) y las
    tools devuelven vacío + nota en vez de error."""
    assert "Finanzas y servicios financieros" not in server._sectores_validos()
    assert "Finanzas y servicios financieros" in server.EMPRESA_SECTOR_KEYWORDS
    assert "Finanzas y servicios financieros" in server._sectores_reconocidos()
    assert server._sector_sin_empresas("Finanzas y servicios financieros") is True

    sector, error = server._validar_sector("Finanzas y servicios financieros")
    assert error is None
    assert sector == "Finanzas y servicios financieros"


def test_buscar_empresas_sector_reconocido_sin_empresas_da_vacio_con_nota():
    r = server.buscar_empresas(sector="Finanzas y servicios financieros")
    assert "error" not in r
    assert r["total_encontrado"] == 0
    assert r["empresas"] == []
    assert r["nota"] is not None and "Finanzas y servicios financieros" in r["nota"]


def test_oportunidades_por_sector_sin_empresas_da_curadas_vacias_con_nota():
    r = server.oportunidades_por_sector("Finanzas y servicios financieros")
    assert "error" not in r
    assert r["oportunidades_curadas"] == []
    # las automáticas SÍ pueden aparecer: se buscan en el texto de las
    # oportunidades/transformaciones directamente, no a través de empresas.
    assert len(r["oportunidades_automaticas_por_keyword"]) > 0
    assert r["nota"] is not None
    assert "ninguna empresa" in r["nota"]


def test_sector_typo_real_sigue_dando_error_con_sugerencias():
    """El caso (a) del fix: un sector inventado/typo, que no está ni entre las
    empresas reales ni en EMPRESA_SECTOR_KEYWORDS, sigue rechazándose."""
    r = server.buscar_empresas(sector="Sector Que No Existe De Verdad")
    assert "error" in r
    assert isinstance(r["sugerencias"], list)

    r2 = server.oportunidades_por_sector("Sector Que No Existe De Verdad")
    assert "error" in r2


def test_sectores_reconocidos_es_union_de_validos_y_keywords():
    reconocidos = server._sectores_reconocidos()
    assert set(reconocidos) == set(server._sectores_validos()) | set(server.EMPRESA_SECTOR_KEYWORDS.keys())
    # hoy hay exactamente 1 sector reconocido sin empresas asignadas
    sin_empresas = [s for s in reconocidos if server._sector_sin_empresas(s)]
    assert sin_empresas == ["Finanzas y servicios financieros"]


def test_buscar_empresas_sector_normal_no_lleva_nota():
    r = server.buscar_empresas(sector="Servicios profesionales", limite=1)
    assert r["nota"] is None
    r2 = server.oportunidades_por_sector("Agroalimentario")
    assert r2["nota"] is None


# ---------------------------------------------------------------------------
# 9. Caso negativo — empresa inexistente, manejo de error sin excepción
# ---------------------------------------------------------------------------


def test_ficha_empresa_inexistente_no_lanza_excepcion():
    r = server.ficha_empresa("empresa-que-no-existe")
    assert "error" in r
    assert "sugerencias_slug" in r
    assert isinstance(r["sugerencias_slug"], list)


def test_ficha_empresa_acronimos_ruido_no_resuelven():
    """AUSA/PVC/OFAC aparecen como texto suelto en objeto_social de otras
    empresas (materiales, agencias, empresas mencionadas de paso) pero no son
    el nombre de ninguna empresa del directorio — deben seguir sin resolver."""
    for query in ("AUSA", "PVC", "OFAC"):
        r = server.ficha_empresa(query)
        assert "error" in r, query


# ---------------------------------------------------------------------------
# 10. Otras regresiones fijadas de sesiones anteriores
# ---------------------------------------------------------------------------


def test_listar_sectores_y_provincias_conteo():
    assert server.listar_sectores()["total"] == 15
    assert server.listar_provincias()["total"] == 16


def test_ambito_transformaciones_conteo_y_consistencia():
    assert len(server.AMBITO_TRANSFORMACIONES) == 73
    from collections import Counter

    conteo = Counter(v["ambito"] for v in server.AMBITO_TRANSFORMACIONES.values())
    assert conteo == {
        "tipo_entidad": 27,
        "transversal": 21,
        "no_aplica_empresas": 16,
        "sin_clasificar": 9,
    }
    # cada num de AMBITO_TRANSFORMACIONES corresponde a una transformación real,
    # y ninguna de ellas debería tener sector propio vía EMPRESA_SECTOR_KEYWORDS
    # (si lo tuviera, no necesitaría estar curada acá).
    for num in server.AMBITO_TRANSFORMACIONES:
        t = server.TRANSFORMACIONES_POR_NUM[num]
        h = server._transformacion_haystack(t)
        sectores = [s for s, p in server._SECTOR_KEYWORD_PATTERNS.items() if p.search(h)]
        assert sectores == [], f"#{num} ya tiene sector {sectores}, no debería estar curado"


def test_empresas_por_oportunidad_incluye_canec_en_curadas():
    r = server.empresas_por_oportunidad("opp-002")
    slugs = {e["slug"] for e in r["empresas_curadas"]}
    assert "consultoria-economica-canec-sa-suc-holg" in slugs


def test_tipo_empresa_normalizado_conteo():
    from collections import Counter

    c = Counter(server._tipo_normalizado(e) for e in server._empresas())
    assert c["Estatal"] == 20
    assert c["No estatal"] == 197
    assert c["Cooperativa"] == 7
    assert c["Inversión extranjera"] == 5
    assert c[None] == 23


def test_impacto_de_reforma_numero_inexistente_da_error():
    r = server.impacto_de_reforma(9999)
    assert "error" in r
    assert "rango_valido" in r
