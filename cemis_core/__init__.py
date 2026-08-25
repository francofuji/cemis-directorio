"""cemis_core — capa de datos y matching compartida por generate.py (build del
sitio cemis.io) y mcp_server/server.py (servidor MCP). Ninguno de los dos
depende del otro: ambos importan de acá.

Extraído de generate.py el 2026-08-24 (antes vivía todo inline ahí y el MCP
importaba generate.py directamente, acoplándolo al pipeline de build del
sitio). Ver mcp_server/PRODUCTIZACION.md, sección 2, para el diagnóstico que
motivó este refactor.
"""
