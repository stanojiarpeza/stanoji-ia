#!/bin/sh
cd /opt/n8n
for i in $(seq 1 40); do
  sleep 3; docker compose exec -T stanoji-ia python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/healthz').read().decode())" 2>/dev/null && { echo "LISTO"; exit 0; }
done
echo "No respondio. Mira el error con:  cd /opt/n8n && sudo docker compose logs --tail 40 stanoji-ia"; exit 1
