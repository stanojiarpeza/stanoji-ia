#!/bin/sh
# Pone, cambia o quita la clave de invitado. Tu clave y tus videos no se tocan.
# Uso:  sudo sh /opt/stanoji-ia/servidor/invitado.sh          (poner o cambiar)
#       sudo sh /opt/stanoji-ia/servidor/invitado.sh quitar
set -e
DIR=/opt/stanoji-ia; ENV="$DIR/.env"; [ -f "$ENV" ] || { echo "Primero instala Stanoji IA."; exit 1; }
umask 077; T=$(mktemp "$DIR/.env.XXXXXX"); trap 'stty echo 2>/dev/null || true; rm -f "$T"' EXIT
grep -v '^INVITADO_HASH=' "$ENV" > "$T"
if [ "$1" = quitar ]; then MSG="Listo: la clave de invitado ya no funciona."
else
  printf "Inventa la clave de invitado (8 letras o mas, distinta de la tuya; no se ve al escribir): "; stty -echo; read -r C; stty echo; echo
  CLAVE_NUEVA="$C" docker run --rm -e CLAVE_NUEVA --env-file "$ENV" stanoji-ia:local python servidor.py invitado >> "$T" || { echo "No se cambio nada."; exit 1; }
  MSG="Listo: comparte el enlace y la clave de invitado por un chat privado."
fi
cp "$T" "$ENV"; cd /opt/n8n; docker compose up -d --no-deps --force-recreate stanoji-ia
sh "$DIR/servidor/comprobar.sh" && echo "$MSG"
