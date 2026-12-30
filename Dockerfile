# Claimward in a container: locked dependencies, non-root, healthcheck.
FROM python:3.12-slim

WORKDIR /app
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock
COPY pyproject.toml LICENSE README.md ./
COPY claimward ./claimward
RUN pip install --no-cache-dir --no-deps . \
    && useradd --system --home /data claimward \
    && mkdir -p /data && chown claimward /data

USER claimward
ENV CLAIMWARD_HOST=0.0.0.0 \
    CLAIMWARD_PORT=8762 \
    CLAIMWARD_DB=/data/claimward.db
EXPOSE 8762
VOLUME ["/data"]
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8762/healthz', timeout=4)"
CMD ["python", "-m", "claimward"]
