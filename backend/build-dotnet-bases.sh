#!/usr/bin/env bash
# Alternative trusted source for x86_64 Debian when MCR CDN is unavailable.
set -euo pipefail
cd "$(dirname "$0")"
[[ "$(uname -m)" == x86_64 ]] || { echo "Alternative base supports linux-x64 only" >&2; exit 1; }
ctx=$(mktemp -d)
trap 'rm -rf "$ctx"' EXIT
cp Dockerfile.dotnet-base "$ctx/Dockerfile"
build_base() {
    local url=$1 sha=$2 image=$3
    curl --fail --location --silent --show-error --retry 2 "$url" -o "$ctx/dotnet.tar.gz"
    printf '%s  %s\n' "$sha" "$ctx/dotnet.tar.gz" | sha512sum -c -
    docker build --build-arg "DOTNET_SHA512=$sha" -t "$image" "$ctx"
}
# Microsoft release metadata, release 10.0.15 / SDK 10.0.404:
# https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json
build_base https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.404/dotnet-sdk-10.0.404-linux-x64.tar.gz \
    577d0eb17fec33d029104c5c63a1ab0accc3e28776274abef2218dbac5af18d2109b5406d26b31d76f5c245215e3ba0926a94c20246c672c41847c9e1eb1dc50 cr-digital/dotnet-sdk:10.0.404
build_base https://builds.dotnet.microsoft.com/dotnet/aspnetcore/Runtime/10.0.15/aspnetcore-runtime-10.0.15-linux-x64.tar.gz \
    704751c6d671b720935a18849e8f10cdb6938549e9cf25493050ebc838a95eb5cb1caa9936d2edae3b85c5975778ed926e9b736e3a2582d861411babba3229c3 cr-digital/aspnet:10.0.15
