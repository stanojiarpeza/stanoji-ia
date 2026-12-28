# Stanoji IA

Un generador de **texto a video entrenado desde cero**, con su propia página web para usarlo.

Escribes una frase como «un zorro salta de noche» y el modelo inventa el video a partir de puro ruido.

![Videos de Mini Veo 3 con frases que nunca vio](imagenes/nunca_vistas_3.webp)

*Estas frases se apartaron antes de entrenar: el modelo nunca las vio y tuvo que combinar lo que aprendió por separado.*

## Resultados

| | Mini Veo 2 | Mini Veo 3 |
|---|---|---|
| Parámetros | 6 millones | 14,5 millones |
| Video | 16 cuadros de 32×32 píxeles | 16 cuadros de 64×64 píxeles |
| Vocabulario | 5 personajes, 6 acciones, 4 lugares: 120 combinaciones | 8 personajes, 8 acciones, 6 lugares: 384 combinaciones |
| Entrenamiento | 870 minutos en una GPU Tesla T4 | 16 horas en dos GPU Tesla T4, en dos sesiones |
| Prueba con frases nunca vistas | **15 de 15** | **40 de 40** |

Para la prueba, cada video generado se compara por programa con 500 dibujos correctos de cada combinación y se revisa si el más parecido es el que se pidió. Las GPU son las gratuitas de Google Colab y Kaggle.

## Cómo funciona

1. **Datos.** Un programa dibuja los videos de ejemplo con su frase.
2. **Entrenamiento.** Se mezcla cada video con ruido y la red intenta recuperar el original (*flow matching*). El error ajusta sus parámetros.
3. **Generación.** Se parte de ruido puro y la red lo limpia en 24 a 40 pasos, guiada por la frase (*classifier-free guidance*).

La red es un transformer de difusión: divide el video en bloques de espacio y tiempo, y los relaciona con las palabras mediante atención.

## La página

![Página web de Stanoji IA](imagenes/pagina.png)

- Acceso con clave y clave opcional de invitado, que solo ve sus propios videos.
- Cola de trabajos y avance en vivo.
- Galería para ver, descargar y borrar videos.
- Unión de varias tomas en una sola escena.
- Selector de modelo: cada versión muestra sus propios personajes, acciones y lugares.

## Tecnologías

- **Modelo:** Python, PyTorch
- **Página:** FastAPI, HTML, CSS y JavaScript sin librerías, FFmpeg
- **Servidor:** Docker, Caddy (HTTPS automático), Oracle Cloud
- **Entrenamiento:** Google Colab y Kaggle, con copias para continuar si se corta la sesión

## Carpetas

- `app/` página, motor de generación y modelos
- `entrenamiento/` código para entrenar Mini Veo 2 y Mini Veo 3
- `servidor/` instalación, actualización y comprobación

## Probarlo en tu computadora

```
pip install torch numpy pillow fastapi uvicorn imageio-ffmpeg
cd app
python servidor.py clave
```

Copia las dos líneas que salen (`CLAVE_HASH` y `SECRETO`) como variables de entorno, agrega `SIN_HTTPS=1` y ejecuta `python servidor.py`. Abre http://127.0.0.1:8000.

Los comandos del servidor están en [`servidor/LEEME.md`](servidor/LEEME.md).

## Limitaciones

- Hace dibujos pequeños, no video realista.
- Solo entiende las palabras de su vocabulario.
- Todavía deja algo de borrón en los movimientos rápidos, y al girar un personaje puede duplicarse por un instante.

## Próximos pasos

- **Mini Veo 4:** formato vertical, videos más largos y dos personajes por escena.

---

Proyecto de **Stanoji Peña**, desarrollado con ayuda de Claude.
