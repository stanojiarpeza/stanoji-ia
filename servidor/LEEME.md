# Servidor

Pensado para convivir con otros servicios de Docker detrás de Caddy, con la configuración en `/opt/n8n`.

- **Instalar:** `sudo sh /opt/stanoji-ia/servidor/instalar.sh TU-DIRECCION`
- **Actualizar:** `sudo sh /opt/stanoji-ia/servidor/actualizar.sh /home/ubuntu/stanoji-ia-v2.zip`
- **Cambiar la clave:** borra `/opt/stanoji-ia/.env`, corre otra vez `instalar.sh` y luego `cd /opt/n8n && sudo docker compose up -d --force-recreate --no-deps stanoji-ia`
- **Clave de invitado:** `sudo sh /opt/stanoji-ia/servidor/invitado.sh` la pone o la cambia; con `quitar` al final, la elimina. El invitado solo ve y borra sus propios videos; tú ves todos.

El archivo `.env` y la carpeta `datos` nunca se suben a GitHub.

**Agregar un modelo:** copia el archivo a `app/modelos/` y añádelo en `app/modelos/versiones.json` con su `motor` (`2` o `3`). El primero de la lista sale elegido.
