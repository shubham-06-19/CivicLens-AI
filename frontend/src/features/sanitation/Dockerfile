FROM node:24-alpine AS build
WORKDIR /app
ARG VITE_OIDC_ISSUER
ENV VITE_OIDC_ISSUER=${VITE_OIDC_ISSUER} VITE_OIDC_CLIENT_ID=civiclens-frontend VITE_API_BASE_URL=""
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npx vite build --config src/features/sanitation/vite.sanitation.config.ts
FROM nginx:1.27-alpine
COPY frontend/src/features/sanitation/nginx.sanitation.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/sanitation /usr/share/nginx/html
EXPOSE 5173
