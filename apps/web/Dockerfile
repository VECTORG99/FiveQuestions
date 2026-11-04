# Web de FiveQuestions: build de Next.js en modo standalone y una imagen final sin dependencias de desarrollo.
FROM docker.io/library/node:24-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

FROM docker.io/library/node:24-alpine AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# NEXT_PUBLIC_API_URL y NEXT_PUBLIC_MAPA_TESELAS_URL se incorporan al compilar.
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_MAPA_TESELAS_URL
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL} NEXT_PUBLIC_MAPA_TESELAS_URL=${NEXT_PUBLIC_MAPA_TESELAS_URL} NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM docker.io/library/node:24-alpine
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]
