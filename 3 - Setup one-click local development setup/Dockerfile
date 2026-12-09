FROM python:3.11.18-slim-bookworm AS build

ENV VIRTUAL_ENV=/opt/venv
RUN python -m venv "$VIRTUAL_ENV"
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

COPY ["3 - Setup one-click local development setup/requirements-runtime.txt", "/tmp/requirements-runtime.txt"]
RUN pip install --no-cache-dir --no-compile -r /tmp/requirements-runtime.txt

FROM python:3.11.18-slim-bookworm AS runtime

LABEL org.opencontainers.image.title="One2N Student API local development" \
      org.opencontainers.image.version="1.3.0" \
      org.opencontainers.image.source="https://github.com/HarshTomar1234/one2n-sre-bootcamp"

ENV VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/app

WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY ["1 - Create a simple REST API Webserver/app.py", "/app/app.py"]
COPY ["1 - Create a simple REST API Webserver/app/", "/app/app/"]
COPY ["1 - Create a simple REST API Webserver/migrations/", "/app/migrations/"]
COPY ["1 - Create a simple REST API Webserver/openapi.yaml", "/app/openapi.yaml"]

USER 10001:10001
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthcheck', timeout=2)"

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "app:create_app()"]
