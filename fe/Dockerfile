# Frontend - Vite Dev Server with Hot Reload
FROM node:22-alpine

WORKDIR /app

# Copy package files
COPY package.json package-lock.json* ./

# Reproducible install from the audited lockfile.
RUN npm ci --silent --no-audit --no-fund

# Copy source code
COPY . .

EXPOSE 5174

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5174"]
