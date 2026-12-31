# Builds the pages with Node (same version as Jenkins) and serves them with nginx (P4-T01).
FROM node:24.24.0-slim AS build
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# "/" means: the API has the same address as the pages. nginx passes /api on.
RUN VITE_API_BASE_URL=/ npm run build

FROM nginx:1.30-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /build/dist /usr/share/nginx/html
