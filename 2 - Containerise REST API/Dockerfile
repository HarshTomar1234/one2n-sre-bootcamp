FROM python:3.11.18-slim-bookworm AS build

ENV VIRTUAL_ENV=/opt/venv
RUN python -m venv "$VIRTUAL_ENV"
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

COPY ["2 - Containerise REST API/requirements-runtime.txt", "/tmp/requirements-runtime.txt"]
RUN pip install --no-cache-dir --no-compile -r /tmp/requirements-runtime.txt

FROM python:3.11.18-slim-bookworm AS runtime

ARG APP_VERSION=1.2.0
LABEL org.opencontainers.image.title="One2N Student API" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.source="https://github.com/HarshTomar1234/one2n-sre-bootcamp"

ENV VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/app \
    DATABASE_URL=sqlite:////app/instance/students.db \
    LOG_LEVEL=INFO

WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY ["1 - Create a simple REST API Webserver/app.py", "/app/app.py"]
COPY ["1 - Create a simple REST API Webserver/app/", "/app/app/"]
COPY ["1 - Create a simple REST API Webserver/migrations/", "/app/migrations/"]
COPY ["1 - Create a simple REST API Webserver/openapi.yaml", "/app/openapi.yaml"]
COPY ["2 - Containerise REST API/entrypoint.sh", "/app/entrypoint.sh"]

RUN mkdir -p /app/instance \
    && chown 10001:10001 /app/instance \
    && chmod 0755 /app/entrypoint.sh

USER 10001:10001
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthcheck', timeout=2)"

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--access-logfile", "-", "--error-logfile", "-", "app:create_app()"]
