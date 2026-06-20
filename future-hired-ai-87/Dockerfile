# syntax=docker/dockerfile:1
# ---- builder ----
FROM node:24-slim AS builder

WORKDIR /app

# Install deps first for better layer caching
COPY package.json package-lock.json* ./
RUN npm ci

# Build the TanStack Start app (node-server preset -> .output/).
# VITE_API_URL is baked into the client bundle at build time.
ARG VITE_API_URL=http://localhost:8000/api/v1
ENV VITE_API_URL=$VITE_API_URL
COPY . .
RUN npm run build

# ---- runtime ----
FROM node:24-slim AS runtime

ENV NODE_ENV=production \
    PORT=3000

WORKDIR /app

# The node-server build is fully self-contained in .output/
COPY --from=builder /app/.output ./.output

EXPOSE 3000
USER node

CMD ["node", ".output/server/index.mjs"]
