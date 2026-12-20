#!/usr/bin/env bash
# Build and push ONLY the sagetv-server-java11-gpu image; other images are not touched.
# docker push requires you to login.  If not already logged in then use the following before running this script
#   docker login --username=myusername
# Update containerversion-gpu prior to running.
set -euo pipefail
cd "$(dirname "$0")"

image=sagetvopen/sagetv-server-java11-gpu
cversion=$(<containerversion-gpu)
echo "GPU container version $cversion read from containerversion-gpu file"

python3 buildJava11Gpu.py build --image "$image:latest"

echo "pushing 'latest' image"
docker push "$image:latest"

echo "tagging and pushing $cversion image"
docker tag "$image:latest" "$image:$cversion"
docker push "$image:$cversion"
