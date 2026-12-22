FROM node:24-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS build
WORKDIR /web
ENV NEXT_TELEMETRY_DISABLED=1
COPY apps/web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web/next.config.mjs apps/web/postcss.config.mjs apps/web/tsconfig.json ./
COPY apps/web/src/ src/
COPY apps/web/public/ public/
COPY apps/web/tools/export-segments.mjs tools/
COPY deploy/policy.mjs deploy/Caddyfile ./
ENV NEXT_PUBLIC_LIFESYNC_PILOT=1
RUN npm run build && node policy.mjs

FROM caddy:2-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0 AS proxy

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
COPY --from=proxy /usr/bin/caddy /usr/bin/caddy
COPY --from=build /web/out/ /srv/
COPY --from=build /web/Caddyfile /etc/caddy/Caddyfile
COPY deploy/render.caddy /etc/caddy/site.d/render.caddy
RUN mkdir -p /etc/caddy/proxy.d && printf 'header_up X-Forwarded-Proto https\n' > /etc/caddy/proxy.d/tls.caddy
COPY apps/api/study_weights.json apps/api/
COPY deploy/hosted.py deploy/
USER 10001:10001
EXPOSE 10000
ENTRYPOINT ["python", "-m", "deploy.hosted"]
