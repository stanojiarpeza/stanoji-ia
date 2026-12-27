#!/bin/sh
# Instala Stanoji IA junto a Collix y n8n. No los modifica ni los reinicia.
# Uso:  sudo sh /opt/stanoji-ia/servidor/instalar.sh TU-NOMBRE.duckdns.org
set -e
DIR=/opt/stanoji-ia; BASE=/opt/n8n; DOMINIO="$1"
echo "$DOMINIO" | grep -Eq '^[a-z0-9-]+(\.[a-z0-9-]+)+$' || { echo "Uso: sudo sh instalar.sh TU-NOMBRE.duckdns.org"; exit 1; }
[ -f "$DIR/app/servidor.py" ] || { echo "Falta la carpeta $DIR con el programa."; exit 1; }
[ -f "$BASE/docker-compose.yml" ] && [ -f "$BASE/Caddyfile" ] || { echo "No encuentro $BASE/docker-compose.yml o $BASE/Caddyfile."; exit 1; }

echo "== 1/5 Revisando espacio"
LIBRE=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); DISCO=$(df -Pm /var/lib | awk 'NR==2{print $4}')
echo "   Memoria libre: ${LIBRE} MB | Disco libre: ${DISCO} MB"
[ "$LIBRE" -ge 1500 ] && [ "$DISCO" -ge 4000 ] || { echo "No hay espacio suficiente (1500 MB de memoria y 4000 MB de disco). No instale nada, para cuidar a Collix."; exit 1; }

echo "== 2/5 Construyendo (la primera vez tarda varios minutos)"
docker build -q -t stanoji-ia:local -f "$DIR/servidor/Dockerfile" "$DIR" >/dev/null

echo "== 3/5 Clave de acceso"
if [ ! -f "$DIR/.env" ]; then
  printf "Inventa la clave para entrar a tu pagina (8 letras o mas; no se ve al escribir): "; stty -echo; read -r C; stty echo; echo
  umask 077; CLAVE_NUEVA="$C" docker run --rm -e CLAVE_NUEVA stanoji-ia:local python servidor.py clave > "$DIR/.env.nuevo" || { rm -f "$DIR/.env.nuevo"; echo "Esa clave no sirve. Vuelve a correr."; exit 1; }
  mv "$DIR/.env.nuevo" "$DIR/.env"; umask 022
else echo "   Se usa la que ya tenias."; fi
mkdir -p "$DIR/datos"; chown 1000 "$DIR/datos"

echo "== 4/5 Agregando el servicio y la direccion"
if ! grep -q '^  stanoji-ia:' "$BASE/docker-compose.yml"; then
  cp "$BASE/docker-compose.yml" "$BASE/docker-compose.yml.antes-stanoji"
  python3 - "$BASE/docker-compose.yml" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
b = '''  stanoji-ia:
    image: stanoji-ia:local
    pull_policy: never
    restart: unless-stopped
    env_file: /opt/stanoji-ia/.env
    cpus: 1.0
    cpu_shares: 256
    mem_limit: 1200m
    volumes:
      - /opt/stanoji-ia/datos:/datos

'''
i = s.find('\nvolumes:')
if i < 0: raise SystemExit('No encontre la seccion volumes: en docker-compose.yml')
open(p, 'w').write(s[:i + 1] + b + s[i + 1:])
PY
fi
cd "$BASE"
docker compose config -q || { cp docker-compose.yml.antes-stanoji docker-compose.yml; echo "La configuracion no era valida: la deje como estaba."; exit 1; }
docker compose up -d --no-deps stanoji-ia
if ! grep -q "^$DOMINIO " Caddyfile; then
  cp Caddyfile Caddyfile.antes-stanoji
  printf '\n%s {\n  encode gzip\n  reverse_proxy stanoji-ia:8000\n}\n' "$DOMINIO" >> Caddyfile
  # se prueba antes de aplicar y se recarga sin cortar Collix
  if docker compose exec -T caddy sh -c 'cat > /tmp/Caddyfile && caddy validate --adapter caddyfile --config /tmp/Caddyfile >/dev/null 2>&1 && caddy reload --adapter caddyfile --config /tmp/Caddyfile' < Caddyfile; then echo "   Direccion agregada."
  else cp Caddyfile.antes-stanoji Caddyfile; echo "Caddy no acepto el cambio: lo deje como estaba."; exit 1; fi
fi
echo "== 5/5 Comprobando"; sh "$DIR/servidor/comprobar.sh" && echo "Abre https://$DOMINIO (el candado puede tardar un minuto)."
