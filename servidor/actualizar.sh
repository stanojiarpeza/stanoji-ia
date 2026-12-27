#!/bin/sh
# Pone una version nueva sin tocar tu clave ni tus videos.  Uso: sudo sh /opt/stanoji-ia/servidor/actualizar.sh /home/ubuntu/stanoji-ia-v2.zip
set -e
DIR=/opt/stanoji-ia; ZIP="$1"; [ -f "$ZIP" ] || { echo "Uso: sudo sh actualizar.sh /ruta/al/stanoji-ia-vX.zip"; exit 1; }
T=$(mktemp -d); unzip -q "$ZIP" -d "$T"; [ -f "$T/stanoji-ia/app/servidor.py" ] || { echo "El zip no parece de Stanoji IA."; rm -rf "$T"; exit 1; }
docker build -q -t stanoji-ia:nueva -f "$T/stanoji-ia/servidor/Dockerfile" "$T/stanoji-ia" >/dev/null
docker tag stanoji-ia:local stanoji-ia:anterior; docker tag stanoji-ia:nueva stanoji-ia:local
cd /opt/n8n; docker compose up -d --no-deps --force-recreate stanoji-ia
if sh "$T/stanoji-ia/servidor/comprobar.sh"; then rm -rf "$DIR/app"; cp -r "$T/stanoji-ia/app" "$DIR/"; cp "$T"/stanoji-ia/servidor/* "$DIR/servidor/"; rm -rf "$T"
else echo "Vuelvo a la version anterior."; docker tag stanoji-ia:anterior stanoji-ia:local; docker compose up -d --no-deps --force-recreate stanoji-ia; rm -rf "$T"; exit 1; fi
