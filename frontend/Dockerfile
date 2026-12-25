FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY index.html vite.config.js tsconfig.json ./
COPY src ./src
COPY public ./public
RUN npm run build

FROM nginx:stable-alpine
ARG EDGE=development
COPY nginx.conf /etc/nginx/nginx.conf
COPY nginx-${EDGE}.conf /etc/nginx/listener.conf
COPY --from=build /app/dist/ /srv/cuckoo/
USER 101:101
EXPOSE 5173 8443
ENTRYPOINT ["nginx", "-g", "daemon off;"]
