# Build Stage
FROM node:20-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

# Serve Stage
FROM nginx:alpine

COPY --from=build /app/dist /usr/share/nginx/html
# Copy standard nginx config if custom routing is needed, but standard Nginx config works fine for this SPA
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
