FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /service
COPY db/requirements.txt db/
COPY apps/api/requirements.txt apps/api/
RUN python -m pip install --no-cache-dir --only-binary=:all: -r apps/api/requirements.txt && python -m pip check
COPY db/database.py db/
COPY db/migrations/ db/migrations/
COPY apps/api/*.py apps/api/
COPY deploy/runtime.py deploy/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=12s --start-period=15s --retries=3 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready',timeout=10).close()"]
ENTRYPOINT ["python", "-m", "deploy.runtime"]
CMD ["serve"]
