# Apresentação final — João Pedro Jacob · 26E3_5
# Imagem do Agente 2 — Planejador de Metas. Segredos não entram aqui: chegam pelo env_file do compose.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.31 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH=/app/.venv/bin:$PATH

RUN useradd --uid 1000 --create-home agente
WORKDIR /app
RUN chown agente:agente /app
USER agente

COPY --chown=agente:agente pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY --chown=agente:agente planner/ planner/
COPY --chown=agente:agente api/ api/
COPY --chown=agente:agente prompts/planejador_v3.md prompts/

EXPOSE 8002
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8002"]
