# ---- Stage 1: Build React App with Vite ----
FROM node:20-alpine AS builder

WORKDIR /app

COPY package.json vite.config.js ./
RUN npm install

COPY index.html ./
COPY src/ ./src/
COPY public/ ./public/

ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL

RUN npm run build


# ---- Stage 2: Serve with Nginx ----
FROM nginx:1.25-alpine AS runtime

RUN rm /etc/nginx/conf.d/default.conf

COPY --from=builder /app/build /usr/share/nginx/html

COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s \
  CMD wget -q http://localhost:80 -O /dev/null || exit 1

CMD ["nginx", "-g", "daemon off;"]
