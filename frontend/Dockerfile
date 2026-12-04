# Keep the builder and runtime on the same Alpine release and Node ABI.
FROM node:22-alpine3.24 AS build
WORKDIR /app
COPY package*.json ./
RUN --mount=type=secret,id=proxy_ca,required=false if [ -f /run/secrets/proxy_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/proxy_ca; fi; npm ci --strict-ssl=true
COPY . .
RUN npm run build

# Only the Node executable and its runtime libraries are required to serve the SPA.
# Do not import the npm/yarn toolchains (and their transitive packages) into this image.
FROM alpine:3.24
RUN addgroup -g 1000 node && adduser -D -u 1000 -G node node
COPY --from=build /usr/local/bin/node /usr/local/bin/node
COPY --from=build /usr/lib/libstdc++.so.6* /usr/lib/
COPY --from=build /usr/lib/libgcc_s.so.1 /usr/lib/
COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
WORKDIR /app
COPY --from=build --chown=node:node /app/dist ./dist
COPY --chown=node:node server.cjs ./
ENV PORT=4200 API_TARGET=http://host.docker.internal:3300
EXPOSE 4200
USER node
CMD ["node","server.cjs"]
