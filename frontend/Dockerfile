# syntax=docker/dockerfile:1.7
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:1.27-alpine AS runtime
RUN addgroup -g 1000 zbid && adduser -D -u 1000 -G zbid zbid \
    && chown -R zbid:zbid /var/cache/nginx /usr/share/nginx/html
COPY --chown=zbid:zbid nginx.conf /etc/nginx/nginx.conf
COPY --from=build --chown=zbid:zbid /app/dist /usr/share/nginx/html
USER zbid
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD wget -qO- http://localhost:8080 || exit 1
CMD ["nginx", "-g", "daemon off;"]
