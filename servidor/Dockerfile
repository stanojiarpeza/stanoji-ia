FROM python:3.12-slim
RUN pip install --no-cache-dir torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir "numpy<3" pillow fastapi uvicorn imageio-ffmpeg
WORKDIR /app
COPY app/ ./
RUN useradd -u 1000 app && mkdir /datos && chown app /datos
USER app
ENV DATOS=/datos ESCUCHA=0.0.0.0 PUERTO=8000 HILOS=1 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=5s --start-period=120s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/healthz')" || exit 1
CMD ["python", "servidor.py"]
