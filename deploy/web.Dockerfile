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
ARG NEXT_PUBLIC_LIFESYNC_LOCAL_MAIL=0
RUN npm run build && node policy.mjs

FROM caddy:2-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0
COPY --from=build /web/out/ /srv/
COPY --from=build /web/Caddyfile /etc/caddy/Caddyfile
RUN caddy fmt --overwrite /etc/caddy/Caddyfile && LIFESYNC_ORIGIN=https://localhost caddy validate --config /etc/caddy/Caddyfile
