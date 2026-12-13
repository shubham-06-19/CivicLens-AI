FROM node:24-alpine AS build
WORKDIR /app
ARG VITE_API_BASE_URL=
ARG VITE_OIDC_ISSUER=http://localhost:8180/realms/civiclens
ARG VITE_OIDC_CLIENT_ID=civiclens-frontend
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL} VITE_OIDC_ISSUER=${VITE_OIDC_ISSUER} VITE_OIDC_CLIENT_ID=${VITE_OIDC_CLIENT_ID}
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run typecheck && npm test && npm run lint && npm run build

FROM nginx:1.27-alpine
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 5173
HEALTHCHECK --interval=20s --timeout=3s --start-period=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:5173/ || exit 1
