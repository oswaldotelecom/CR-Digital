FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build
FROM node:22-alpine
WORKDIR /app
COPY --from=build /app/dist ./dist
COPY server.cjs ./
ENV PORT=4200 API_TARGET=http://host.docker.internal:3300
EXPOSE 4200
USER node
CMD ["node","server.cjs"]
