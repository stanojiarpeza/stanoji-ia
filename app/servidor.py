"""Stanoji IA: pagina privada para crear videos con Mini Veo.  python servidor.py clave  -> crea la clave de acceso"""
import base64, getpass, hashlib, hmac, io, json, os, queue, random, re, secrets, subprocess, sys, threading, time, traceback
from pathlib import Path

AQUI = Path(__file__).parent; DATOS = Path(os.environ.get('DATOS', AQUI / 'datos'))
def huella(clave, sal=None):
    sal = sal or secrets.token_bytes(16); return sal.hex() + ':' + hashlib.scrypt(clave.encode(), salt=sal, n=2 ** 14, r=8, p=1).hex()
def es_clave(clave, h): return ':' in h and hmac.compare_digest(huella(clave, bytes.fromhex(h.split(':')[0])), h)
if __name__ == '__main__' and sys.argv[1:] in (['clave'], ['invitado']):
    c = os.environ.get('CLAVE_NUEVA') or getpass.getpass('Clave: ')
    if len(c) < 8: sys.exit('La clave necesita al menos 8 caracteres.')
    if sys.argv[1] == 'invitado':
        if es_clave(c, os.environ.get('CLAVE_HASH', '')): sys.exit('La clave de invitado no puede ser la misma que la tuya.')
        print('INVITADO_HASH=' + huella(c)); sys.exit()
    print('CLAVE_HASH=' + huella(c)); print('SECRETO=' + secrets.token_hex(32)); sys.exit()

import imageio_ffmpeg, motor, motor3, torch, uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image
from pydantic import BaseModel, Field

HASH, SECRETO, INVITADO = os.environ.get('CLAVE_HASH', ''), os.environ.get('SECRETO', ''), os.environ.get('INVITADO_HASH', '')
if ':' not in HASH or len(SECRETO) < 32: sys.exit('Faltan CLAVE_HASH y SECRETO. Crealos con: python servidor.py clave')
SEGURA = os.environ.get('SIN_HTTPS') != '1'; DURACION = 30 * 86400; FPS = 9; LADO_VIDEO = 576; MAX_COLA = 12; COLA_INVITADO = 4; VIDEOS_INVITADO = 40
VIDEOS = DATOS / 'videos'; VIDEOS.mkdir(parents=True, exist_ok=True); FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
torch.set_num_threads(int(os.environ.get('HILOS', '2')))
VERSIONES = [v for v in json.loads((AQUI / 'modelos/versiones.json').read_text('utf8')) if (AQUI / f"modelos/{v['id']}.pt").exists()]
MOTORES = {'2': motor, '3': motor3}; MOTOR = {v['id']: MOTORES[v['motor']] for v in VERSIONES}
NOMBRE = {'condor': 'cóndor', 'colibri': 'colibrí', 'amaru': 'Amaru'}; candado = threading.Lock(); cola = queue.Queue(); trabajos = {}; redes = {}; fallos = {}
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

# ------------------------------------------------------------------ acceso
def firmar(vence, rol='dueno'): return hmac.new((SECRETO + (HASH if rol == 'dueno' else 'invitado' + INVITADO)).encode(), str(vence).encode(), 'sha256').hexdigest()
def sesion(req: Request):
    """Devuelve 'dueno' o 'invitado'. Cada clave firma distinto: al cambiar una, sus sesiones dejan de valer."""
    vence, _, firma = req.cookies.get('sesion', '').partition('.')
    if vence.isascii() and vence.isdigit() and firma.isascii() and int(vence) > time.time():
        for rol in ('dueno', 'invitado') if ':' in INVITADO else ('dueno',):
            if hmac.compare_digest(firma, firmar(vence, rol)): return rol
    raise HTTPException(401, 'Entra con tu clave.')
def es_suyo(ficha, rol): return rol == 'dueno' or ficha.get('de') == 'invitado'
class Entrada(BaseModel): clave: str = Field(max_length=200)
@app.post('/api/entrar')
def entrar(d: Entrada, req: Request, res: Response):
    ip = req.headers.get('x-forwarded-for', req.client.host).split(',')[-1].strip(); ahora = time.time()
    with candado:
        for k in [k for k, v in fallos.items() if v[-1] < ahora - 900]: del fallos[k]
        if len([t for t in fallos.get(ip, []) if t > ahora - 900]) >= 8: raise HTTPException(429, 'Demasiados intentos. Espera 15 minutos.')
    rol = 'dueno' if es_clave(d.clave, HASH) else 'invitado' if es_clave(d.clave, INVITADO) else None
    if not rol:
        with candado: fallos.setdefault(ip, []).append(ahora)
        raise HTTPException(401, 'La clave no es correcta.')
    vence = int(ahora + DURACION); res.set_cookie('sesion', f'{vence}.{firmar(vence, rol)}', max_age=DURACION, httponly=True, secure=SEGURA, samesite='strict'); return {'ok': True}
@app.post('/api/salir')
def salir(res: Response): res.delete_cookie('sesion'); return {'ok': True}

# ------------------------------------------------------------------ frases
def entender(texto, motor):
    """Busca personaje, accion y lugar en la frase. Devuelve (frase exacta para la red, frase bonita)."""
    t = ' ' + ' '.join(re.sub(r'[^\w\s]', ' ', ' '.join(motor.limpiar(texto))).split()) + ' '
    def halla(ops): return next((o for o in ops if f" {' '.join(motor.limpiar(o))} " in t), None)
    p, a, l = halla(motor.PERSONAJES), halla(motor.ACCIONES), halla(motor.LUGARES)
    falta = [n for n, v in (('un personaje', p), ('una acción', a), ('un lugar', l)) if not v]
    if falta: raise HTTPException(422, 'A la frase le falta ' + ' y '.join([', '.join(falta[:-1]), falta[-1]] if len(falta) > 1 else falta) + ' que el modelo conozca. Usa los botones para elegir.')
    f = motor.frase(p, a, l); return f, f.replace(p, NOMBRE.get(p, p))

# ------------------------------------------------------------------ videos
def guardar_mp4(cuadros, ruta):
    alto, ancho = cuadros.shape[1:3]; tmp = ruta.with_suffix('.tmp.mp4')
    subprocess.run([FFMPEG, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{ancho}x{alto}', '-r', str(FPS), '-i', '-', '-vf', f'scale={LADO_VIDEO}:{LADO_VIDEO}:flags=neighbor,fps=27',
                    '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(tmp)], input=cuadros.tobytes(), check=True, timeout=120); tmp.replace(ruta)
def anotar(ficha): f = VIDEOS / f"{ficha['id']}.json"; t = f.with_suffix('.tmp'); t.write_text(json.dumps(ficha, ensure_ascii=False), 'utf8'); t.replace(f)
def nuevo_id(): return f'{int(time.time() * 1000):x}{secrets.token_hex(3)}'
def obrero():
    while True:
        tr = cola.get()
        try:
            tr['estado'] = 'creando'; v = tr['version']; motor = MOTOR[v]
            if v not in redes: redes.clear(); redes[v] = motor.cargar(AQUI / f'modelos/{v}.pt')
            t0 = time.time(); q = motor.generar(redes[v], tr['exacta'], tr['semilla'], avance=lambda p: tr.update(avance=p)); guardar_mp4(q, VIDEOS / f"{tr['id']}.mp4")
            anotar(dict(id=tr['id'], tipo='video', frase=tr['frase'], version=v, semilla=tr['semilla'], de=tr['de'], creado=time.time(), tardo=round(time.time() - t0, 1), duracion=round(motor.CUADROS / FPS, 1)))
            with candado: trabajos.pop(tr['id'], None)
        except Exception: traceback.print_exc(); tr.update(estado='error', visto=time.time())
threading.Thread(target=obrero, daemon=True).start()

class Pedido(BaseModel):
    frase: str = Field(max_length=200); version: str = Field(max_length=20); cantidad: int = Field(1, ge=1, le=4); semilla: int | None = Field(None, ge=0, le=999999)
@app.post('/api/crear')
def crear(d: Pedido, rol: str = Depends(sesion)):
    if d.version not in {v['id'] for v in VERSIONES}: raise HTTPException(422, 'Esa versión del modelo no existe.')
    exacta, bonita = entender(d.frase, MOTOR[d.version]); n = 1 if d.semilla is not None else d.cantidad; ids = []
    hechos = len(fichas(rol)) if rol == 'invitado' else 0
    with candado:
        if rol == 'invitado':
            mios = len([t for t in trabajos.values() if t['de'] == rol and t['estado'] != 'error'])
            if mios + n > COLA_INVITADO: raise HTTPException(429, f'Puedes tener hasta {COLA_INVITADO} videos en espera. Deja que terminen.')
            if hechos + mios + n > VIDEOS_INVITADO: raise HTTPException(429, f'Llegaste a {VIDEOS_INVITADO} videos. Borra alguno para crear más.')
        if len([t for t in trabajos.values() if t['estado'] != 'error']) + n > MAX_COLA: raise HTTPException(429, 'Ya hay varios videos en espera. Deja que terminen.')
        for _ in range(n):
            t = dict(id=nuevo_id(), de=rol, frase=bonita, exacta=exacta, version=d.version, semilla=d.semilla if d.semilla is not None else random.randrange(10 ** 6), estado='espera', avance=0.); trabajos[t['id']] = t; cola.put(t); ids.append(t['id'])
    return {'ids': ids}
def fichas(rol): return [f for f in (json.loads(r.read_text('utf8')) for r in sorted(VIDEOS.glob('*.json'), reverse=True)) if es_suyo(f, rol)]
@app.get('/api/videos')
def listar(rol: str = Depends(sesion)):
    with candado:
        for k in [k for k, t in trabajos.items() if t['estado'] == 'error' and time.time() - t.get('visto', 0) > 20]: del trabajos[k]
        pend = [{k: t[k] for k in ('id', 'de', 'frase', 'version', 'estado', 'avance')} for t in trabajos.values() if es_suyo(t, rol)]
    return {'pendientes': pend, 'videos': fichas(rol)}
def ruta_video(id, rol):
    f = VIDEOS / f'{id}.json'
    if not re.fullmatch(r'[0-9a-f]{8,40}', id) or not f.exists() or not es_suyo(json.loads(f.read_text('utf8')), rol): raise HTTPException(404, 'Ese video ya no existe.')
    return VIDEOS / f'{id}.mp4'
@app.get('/api/videos/{id}.mp4')
def ver(id: str, bajar: int = 0, rol: str = Depends(sesion)):
    r = ruta_video(id, rol); return FileResponse(r, media_type='video/mp4', filename=f'stanoji-ia-{id}.mp4' if bajar else None, headers={'Cache-Control': 'private, max-age=86400'})
@app.delete('/api/videos/{id}')
def borrar(id: str, rol: str = Depends(sesion)): r = ruta_video(id, rol); r.with_suffix('.json').unlink(missing_ok=True); r.unlink(missing_ok=True); return {'ok': True}
class Union(BaseModel): ids: list[str] = Field(min_length=2, max_length=60)
@app.post('/api/unir')
def unir(d: Union, rol: str = Depends(sesion)):
    if rol == 'invitado' and len(fichas(rol)) >= VIDEOS_INVITADO: raise HTTPException(429, f'Llegaste a {VIDEOS_INVITADO} videos. Borra alguno para crear más.')
    rutas = [ruta_video(i, rol) for i in d.ids]; id = nuevo_id(); lista = DATOS / f'{id}.txt'; lista.write_text(''.join(f"file '{r.resolve()}'\n" for r in rutas)); sal = VIDEOS / f'{id}.mp4'; tmp = VIDEOS / f'{id}.tmp.mp4'
    try: subprocess.run([FFMPEG, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lista), '-c', 'copy', '-movflags', '+faststart', str(tmp)], check=True, timeout=120); tmp.replace(sal)
    finally: lista.unlink(missing_ok=True); tmp.unlink(missing_ok=True)
    dur = sum(json.loads(r.with_suffix('.json').read_text('utf8'))['duracion'] for r in rutas); anotar(dict(id=id, tipo='escena', frase=f'Escena de {len(rutas)} tomas', version='', semilla=0, de=rol, creado=time.time(), duracion=round(dur, 1))); return {'id': id}

# ------------------------------------------------------------------ pagina
def png(a, lado): b = io.BytesIO(); Image.fromarray(a.clip(0, 255).astype('uint8')).resize((lado, lado), 0).save(b, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
def ficha_motor(m): return dict(personajes=[dict(id=p, nombre=NOMBRE.get(p, p), articulo=m.ARTICULO.get(p, 'una'), imagen=png(m.figura(p), m.SP * 6)) for p in m.PERSONAJES], acciones=m.ACCIONES, lugares=[dict(nombre=l, imagen=png(m.fondo(l), 128)) for l in m.LUGARES], proporcion=m.SP / m.LADO)
OPCIONES = dict(versiones=VERSIONES, motores={k: ficha_motor(MOTORES[k]) for k in {v['motor'] for v in VERSIONES}})
@app.get('/api/opciones')
def opciones(rol: str = Depends(sesion)): return {**OPCIONES, 'rol': rol}
@app.get('/healthz')
def vivo(): return {'ok': True, 'versiones': len(VERSIONES)}
@app.get('/')
def inicio(): return FileResponse(AQUI / 'publico/index.html', headers={'Cache-Control': 'no-cache'})
@app.middleware('http')
async def cabeceras(req, sigue):
    r = await sigue(req); r.headers.update({'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer', 'X-Robots-Tag': 'noindex',
        'Content-Security-Policy': "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'"}); return r
if __name__ == '__main__': uvicorn.run(app, host=os.environ.get('ESCUCHA', '127.0.0.1'), port=int(os.environ.get('PUERTO', '8000')), access_log=False)
