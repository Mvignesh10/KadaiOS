FROM node:22-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .

ENV EXPO_PUBLIC_SAME_ORIGIN=true \
    EXPO_NO_TELEMETRY=1
RUN npx expo export --platform web

FROM nginx:1.30.8-alpine

COPY nginx.conf.template /etc/nginx/kadaios.conf.template
COPY --chmod=755 nginx-startup.sh /docker-entrypoint.d/25-kadaios-config.sh
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 3000

CMD ["nginx", "-g", "daemon off;"]
