# ==============================================================================
# Offline-First Bitcoin Investigative Intelligence Platform
# Frontend Dockerfile
# ==============================================================================

# Build Stage
FROM node:20-alpine AS build

WORKDIR /app

# Copy dependency specifications
COPY package.json ./

# Clean install dependencies
RUN npm install

# Copy source files
COPY . ./

# Build production bundle
RUN npm run build

# Production Runtime Stage (Nginx)
FROM nginx:alpine

# Copy custom nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy compiled assets from build stage
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 3001

HEALTHCHECK --interval=20s --timeout=5s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://127.0.0.1:3001/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
