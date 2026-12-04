ARG DOTNET_SDK_IMAGE=mcr.microsoft.com/dotnet/sdk:10.0
ARG DOTNET_ASPNET_IMAGE=mcr.microsoft.com/dotnet/aspnet:10.0
FROM ${DOTNET_SDK_IMAGE} AS build
WORKDIR /src
COPY CrDigital.Api/CrDigital.Api.csproj CrDigital.Api/
RUN --mount=type=secret,id=proxy_ca,required=false \
    if [ -f /run/secrets/proxy_ca ]; then export SSL_CERT_FILE=/run/secrets/proxy_ca; fi; \
    dotnet restore CrDigital.Api/CrDigital.Api.csproj
COPY CrDigital.Api/ CrDigital.Api/
RUN dotnet publish CrDigital.Api/CrDigital.Api.csproj -c Release --no-restore -o /app
FROM ${DOTNET_ASPNET_IMAGE}
WORKDIR /app
COPY --from=build /app .
ENV ASPNETCORE_URLS=http://+:3300
EXPOSE 3300
USER app
ENTRYPOINT ["dotnet","CrDigital.Api.dll"]
