#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker build -t gomo-authlab:local .
if docker container inspect gomo-authlab >/dev/null 2>&1; then
  [ "$(docker inspect -f '{{ index .Config.Labels "br.gomo.lab" }}' gomo-authlab)" = "v2" ] || { echo "Nome de contêiner já ocupado."; exit 1; }
  docker rm -f gomo-authlab
fi
docker run -d --name gomo-authlab --label br.gomo.lab=v2 --restart unless-stopped -p 127.0.0.1:8090:8000 -v gomo-authlab-data:/app/data gomo-authlab:local
for i in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8090/health/database 2>/dev/null; then
    echo; echo 'Gomo pronta. Use o túnel SSH descrito no README.'; exit 0
  fi
  sleep 1
done
docker logs --tail 15 gomo-authlab
exit 1
