FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY CrDigital.Api/CrDigital.Api.csproj CrDigital.Api/
RUN dotnet restore CrDigital.Api/CrDigital.Api.csproj
COPY CrDigital.Api/ CrDigital.Api/
RUN dotnet publish CrDigital.Api/CrDigital.Api.csproj -c Release --no-restore -o /app
FROM mcr.microsoft.com/dotnet/aspnet:10.0
WORKDIR /app
COPY --from=build /app .
ENV ASPNETCORE_URLS=http://+:3300
EXPOSE 3300
USER app
ENTRYPOINT ["dotnet","CrDigital.Api.dll"]
