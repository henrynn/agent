FROM node:20-alpine AS build

WORKDIR /app/frontend

COPY frontend/package.json /app/frontend/package.json
COPY frontend/package-lock.json /app/frontend/package-lock.json
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY frontend /app/frontend
RUN npm run build

FROM nginx:1.27-alpine

COPY infra/containers/frontend-entrypoint.sh /docker-entrypoint.d/40-runtime-config.sh
RUN chmod +x /docker-entrypoint.d/40-runtime-config.sh

COPY --from=build /app/frontend/dist /usr/share/nginx/html

EXPOSE 80