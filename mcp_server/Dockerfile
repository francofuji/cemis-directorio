# Build desde la raíz del repo: docker build -f mcp_server/Dockerfile -t cemis_mcp .
# (necesita cemis_core/, data.py, oportunidades_data.py, estados_transformaciones.py
# y empresas_data.json, que viven fuera de mcp_server/)
#
# A propósito NO copia generate.py ni el resto del pipeline de build del
# sitio — eso es justamente lo que el desacople a cemis_core/ permite: el
# servidor MCP corre con una superficie mínima, sin nada del generador HTML.
FROM python:3.11-slim

WORKDIR /app

COPY mcp_server/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY cemis_core/ ./cemis_core/
COPY data.py oportunidades_data.py estados_transformaciones.py empresas_data.json ./
COPY mcp_server/server.py ./mcp_server/server.py

ENV MCP_TRANSPORT=streamable-http
ENV MCP_HOST=0.0.0.0
ENV MCP_PORT=8000
EXPOSE 8000

CMD ["python", "mcp_server/server.py"]
