FROM python:3.14-slim-trixie AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/uv
WORKDIR /service

# Dependencies change less than the code, so they get their own cached layer
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev


FROM python:3.14-slim-trixie

RUN useradd --no-create-home --uid 10001 notificaciones
WORKDIR /service

COPY --from=builder /service/.venv .venv
COPY app app
COPY sql sql

ENV PATH="/service/.venv/bin:$PATH"
USER 10001
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
