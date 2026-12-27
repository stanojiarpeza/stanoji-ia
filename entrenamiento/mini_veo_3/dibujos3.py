"""Dibujos de Mini Veo 3: personajes y lugares hechos por programa, con bordes suaves (64x64)."""
import math, numpy as np
from PIL import Image, ImageDraw
CUADROS, LADO, SP, FASES, Z = 16, 64, 28, 8, 10
class Lienzo:
    def __init__(s, w, h=None, fondo=(0, 0, 0, 0)): s.i = Image.new('RGBA', (w * Z, (h or w) * Z), fondo); s.d = ImageDraw.Draw(s.i)
    def e(s, x, y, rx, ry, c): s.d.ellipse([(x - rx) * Z, (y - ry) * Z, (x + rx) * Z, (y + ry) * Z], fill=c)
    def p(s, pts, c): s.d.polygon([(x * Z, y * Z) for x, y in pts], fill=c)
    def l(s, pts, g, c):
        s.d.line([(x * Z, y * Z) for x, y in pts], fill=c, width=int(g * Z), joint='curve')
        for x, y in pts: s.e(x, y, g / 2, g / 2, c)
    def fin(s):      # reduce con el color premultiplicado para que no salgan bordes oscuros
        a = np.asarray(s.i, np.float32) / 255; a[..., :3] *= a[..., 3:]; h, w = a.shape[0] // Z, a.shape[1] // Z; return a.reshape(h, Z, w, Z, 4).mean((1, 3))
NEG = (28, 20, 26)
def patas(L, xs, y0, y1, w, g, c, pie=None, paso=1.7):
    for i, x in enumerate(xs):
        dx = paso * math.sin(w + (0, math.pi, math.pi, 0)[i % 4]); L.l([(x, y0), (x + dx * .4, (y0 + y1) / 2), (x + dx, y1)], g, c)
        if pie: L.e(x + dx - .3, y1, g * .7, g * .45, pie)
def alpaca(L, w):
    c, o = (246, 236, 216), (214, 194, 162); b = .3 * math.sin(2 * w); patas(L, (11, 20), 19, 25.6, w, 1.9, o, NEG); patas(L, (13, 22), 19, 25.6, w + math.pi, 1.9, c, NEG)
    L.e(24.3, 14.5 + b, 1.8, 1.8, c); L.e(16.8, 16.5 + b, 8, 4.8, c); L.l([(10.5, 15 + b), (8.8, 7 + b)], 4.6, c); L.e(8, 5.6 + b, 3, 2.7, c); L.e(5.3, 6.6 + b, 2, 1.5, o); L.l([(8, 4 + b), (7.6, 1.6 + b)], 1.1, c); L.l([(9.8, 4 + b), (10.2, 1.7 + b)], 1.1, c)
    L.e(7, 5.3 + b, .7, .8, NEG); L.p([(12.5, 11.8 + b), (21, 11.8 + b), (22, 18.6 + b), (12, 18.6 + b)], (222, 52, 130)); L.l([(12.4, 17 + b), (21.7, 17 + b)], 1.1, (255, 205, 50))
    for x in (14.3, 17, 19.7): L.e(x, 14.3 + b, .9, .9, (60, 205, 190))
def felino(L, w, c, o, zorro):
    b = .3 * math.sin(2 * w); t = 1.3 * math.sin(w)
    if zorro: L.l([(21, 16 + b), (24, 14 + t), (25.2, 11.5 + t)], 4.2, c); L.e(25.3, 10 + t, 1.7, 1.9, (252, 250, 245))
    else: L.l([(22, 16 + b), (25, 14 + t * .5), (25.3, 9 + t), (23.4, 7.4 + t)], 1.5, c); L.e(23.3, 7.4 + t, 1, 1, o)
    patas(L, (10, 19.5), 18, 25.6, w, 1.9, o, o); patas(L, (12, 21.5), 18, 25.6, w + math.pi, 1.9, c, NEG if zorro else o); L.e(16, 17 + b, 7.6, 3.9, c); L.e(14.5, 19.2 + b, 5, 1.6, (250, 240, 222)); L.e(9.5, 15 + b, 3.6, 3.6, c)
    k = 1.6 if zorro else 0
    for x in (5.4, 9): L.p([(x - 1.6, 10.6 + b), (x + 1.5, 10.6 + b), (x - .1, 7 - k + b)], c) if zorro else L.e(x, 8.8 + b, 1.35, 1.35, c)
    L.e(7.2, 12 + b, 3.9, 3.5, c)
    if zorro: L.p([(6.5, 11.4 + b), (6.5, 15 + b), (1.4, 14 + b)], (252, 250, 245)); L.p([(7, 10.5 + b), (6.8, 13 + b), (1.4, 13.6 + b)], c); L.e(1.7, 13.6 + b, .8, .7, NEG)
    else: L.e(4.9, 13.4 + b, 2.1, 1.6, (250, 240, 222)); L.e(3.9, 12.6 + b, .9, .6, (150, 70, 70))
    L.e(6.2, 11.4 + b, .75, .85, NEG)
def zorro(L, w): felino(L, w, (238, 122, 38), (176, 78, 26), True)
def puma(L, w): felino(L, w, (206, 160, 104), (152, 108, 64), False)
def condor(L, w):
    a = math.sin(w); c, o = (62, 58, 80), (92, 88, 114); L.p([(20, 14), (27, 12.5), (27, 17.5), (20, 17)], c); L.p([(13, 14), (20, 14), (23, 14 - 11 * a), (17.5, 14 - 13 * a), (13.5, 14 - 8 * a)], o)
    L.e(15.5, 15.5, 6.6, 3.4, c); L.p([(12, 14), (19.5, 14.5), (21.5, 14 - 9 * a), (15.5, 14 - 12.5 * a), (11.5, 14 - 6 * a)], (44, 40, 60)); L.l([(16, 14 - 4 * a), (18.6, 14 - 7.6 * a)], 1.3, (235, 235, 240)); L.e(9, 14, 1.8, 2.3, (250, 250, 250)); L.e(6.7, 12.3, 2.2, 1.9, (226, 128, 118)); L.p([(5.2, 11.5), (5.2, 13.6), (2.2, 13.9)], (246, 196, 60)); L.e(6.3, 11.8, .6, .6, NEG); L.l([(14, 19), (13.6, 21)], .9, (246, 196, 60)); L.l([(17, 19), (16.8, 21)], .9, (246, 196, 60))
def colibri(L, w):
    a = math.sin(2 * w + .4); v = (30, 176, 112); L.p([(18, 17), (25.5, 20), (25, 23.5), (17, 19.5)], (24, 110, 130)); L.p([(13, 14), (18, 15), (21.5, 14 - 9 * a), (16.5, 14 - 10 * a)], (150, 225, 215)); L.e(14.5, 16.4, 5.2, 3.2, v); L.e(12.4, 17.6, 3.4, 1.9, (235, 245, 235)); L.e(9.2, 12.8, 3, 2.8, v); L.e(9.5, 15.2, 2.2, 1.3, (226, 40, 130)); L.l([(6.6, 13), (.8, 13.8)], .8, NEG); L.e(8.4, 12.2, .75, .8, NEG); L.p([(12.5, 15), (17.5, 15.5), (20, 14 - 7 * a), (14.5, 14 - 9 * a)], (84, 208, 176))
def pastora(L, w):
    b = .25 * math.sin(2 * w); piel, r = (190, 122, 80), (206, 42, 48); patas(L, (12.3, 15.7), 21, 26, w, 1.8, piel, NEG, 1.3); L.p([(10.5, 15 + b), (17.5, 15 + b), (20.5, 23.2), (7.5, 23.2)], (72, 40, 108)); L.l([(8, 22), (20, 22)], 1.1, (255, 205, 50))
    s = 1.6 * math.sin(w); L.l([(9.5, 14 + b), (7.5 + s * .5, 18.5)], 1.7, piel); L.l([(18.5, 14 + b), (20.5 - s * .5, 18.5)], 1.7, piel); L.p([(11, 10.4 + b), (17, 10.4 + b), (21, 17.6 + b), (14, 19 + b), (7, 17.6 + b)], r); L.l([(8.2, 16 + b), (14, 17.2 + b), (19.8, 16 + b)], 1, (255, 205, 50)); L.l([(9.6, 13.7 + b), (14, 14.6 + b), (18.4, 13.7 + b)], .9, (60, 205, 190))
    for x in (10.4, 17.6): L.l([(x, 7.5 + b), (x - .3, 13 + b)], 1.4, NEG)
    L.e(14, 7.4 + b, 3.6, 3.7, piel); L.e(14, 4.4 + b, 6.6, 1.5, (96, 60, 38)); L.p([(10.8, 4.4 + b), (17.2, 4.4 + b), (16.2, .8 + b), (11.8, .8 + b)], (120, 76, 46)); L.l([(11, 3.7 + b), (17, 3.7 + b)], .9, r); L.e(12.2, 7.7 + b, .6, .75, NEG); L.e(15.2, 7.7 + b, .6, .75, NEG); L.l([(13, 9.6 + b), (14.6, 9.6 + b)], .5, (140, 50, 50))
def cuerpo(L, w, c, o, n, x0, x1, y, amp, g0, g1):
    P = [(x0 + (x1 - x0) * i / n, y + amp * (.35 + .65 * i / n) * math.sin(i / n * 7.5 - w)) for i in range(n + 1)]
    for i, (a, b) in enumerate(zip(P, P[1:])): L.l([a, b], g0 + (g1 - g0) * i / n, c)
    for i in range(2, n - 1, 3): L.e(*P[i], (g0 + (g1 - g0) * i / n) * .24, (g0 + (g1 - g0) * i / n) * .3, o)
    return P
def serpiente(L, w):
    P = cuerpo(L, w, (56, 196, 122), (246, 210, 70), 26, 6, 27, 20.5, 3.2, 4.6, 1.2); x, y = P[0]; L.e(x - .8, y - 1.6, 3.6, 2.7, (56, 196, 122)); L.e(x - 1.6, y - 2.4, .85, .95, (255, 226, 90)); L.e(x - 1.8, y - 2.4, .45, .7, NEG)
    if math.sin(w) > -.2: L.l([(x - 4, y - 1), (x - 5.6, y - .8)], .6, (226, 40, 60))
def amaru(L, w):
    a = math.sin(w); t, m, o = (24, 128, 132), (196, 40, 120), (250, 196, 60); L.p([(13, 16), (20, 17), (25, 11 - 7 * a), (18.5, 9 - 8 * a), (13.5, 10 - 5 * a)], (120, 42, 104)); P = cuerpo(L, w, t, o, 26, 9, 27, 19.5, 2.8, 5.4, 1.6); L.p([(26, P[-1][1] - 2.2), (27.9, P[-1][1]), (26, P[-1][1] + 2.2), (24.6, P[-1][1])], m)
    L.l([(10.5, P[0][1]), (8.8, 12.5), (8, 9)], 4.8, t); L.p([(10, 16), (16.5, 17), (22, 11 - 8 * a), (15, 8 - 9 * a), (10.5, 10 - 5 * a)], m); L.l([(12, 14), (16, 9.5 - 6 * a)], .9, o)
    for k in range(4): L.p([(9.5, 4.6 + 2 * k), (9.5, 7.2 + 2 * k), (13.4, 3.6 + 2.2 * k)], (m, o, (60, 205, 190), m)[k])
    L.e(7, 7.4, 3.8, 3.1, t); L.e(3.6, 8.6, 2.6, 1.8, t); L.l([(1.8, 9.6), (5.5, 9.9)], .6, NEG); L.l([(8, 5), (9.4, 1.2)], 1.3, o); L.l([(5.8, 5), (6, 1.4)], 1.2, o); L.e(6, 6.7, 1.25, 1.15, (255, 226, 60)); L.e(5.8, 6.7, .5, .95, NEG)
FIG = dict(alpaca=alpaca, puma=puma, zorro=zorro, condor=condor, colibri=colibri, pastora=pastora, serpiente=serpiente, amaru=amaru)
PERSONAJES = list(FIG); ARTICULO = {p: 'un' for p in ('puma', 'zorro', 'condor', 'colibri', 'amaru')}
ACCIONES = ['camina a la derecha', 'camina a la izquierda', 'sube', 'baja', 'salta', 'vuela', 'gira', 'baila']
def _hoja(f, w, giro=0):
    L = Lienzo(SP); f(L, w)
    if giro: L.i = L.i.rotate(giro, Image.BICUBIC, center=(14 * Z, 24 * Z))
    return L.fin()
SPR = {(n, k): _hoja(f, 2 * math.pi * k / FASES) for n, f in FIG.items() for k in range(FASES)}
BAILE = {(n, k): _hoja(f, 2 * math.pi * k / FASES, 13 * math.sin(2 * math.pi * k / FASES)) for n, f in FIG.items() for k in range(FASES)}
def _ancho(s, q):      # personaje visto con otro ancho (para girar); q negativo = mira al otro lado
    if q < 0: s = s[:, ::-1]
    n = max(3, int(round(abs(q) * SP))); a = np.stack([np.asarray(Image.fromarray(s[..., c]).resize((n, SP), Image.BOX if n < SP else Image.NEAREST)) for c in range(4)], -1); r = np.zeros_like(s); i = (SP - n) // 2; r[:, i:i + n] = a; return r
GIRO = {(n, k): _ancho(SPR[(n, k % FASES)], math.cos(2 * math.pi * k / 16)) for n in FIG for k in range(16)}

PISO = 54      # linea del suelo
def _fondo(l):
    r = np.random.default_rng(7); L = Lienzo(LADO, LADO, (0, 0, 0, 255)); cielo = {'de noche': ((10, 12, 46), (44, 52, 118)), 'en la nieve': ((112, 164, 216), (206, 226, 242)), 'al atardecer': ((92, 44, 120), (255, 158, 78)), 'en la selva': ((20, 74, 62), (112, 168, 92)), 'en el pueblo': ((92, 160, 226), (222, 236, 240)), 'en la cueva': ((14, 22, 40), (40, 62, 92))}[l]
    for y in range(LADO * 2): q = min(1, y / (PISO * 2)); L.p([(0, y / 2), (LADO, y / 2), (LADO, y / 2 + .6), (0, y / 2 + .6)], tuple(int(a + (b - a) * q) for a, b in zip(*cielo)))
    monte = lambda pts, c: L.p([(0, LADO)] + pts + [(LADO, LADO)], c); suelo = lambda c, c2: (L.p([(0, PISO), (LADO, PISO), (LADO, LADO), (0, LADO)], c), L.p([(0, PISO), (LADO, PISO), (LADO, PISO + 1.2), (0, PISO + 1.2)], c2))
    if l == 'de noche':
        for _ in range(26): x, y = r.uniform(1, 63), r.uniform(1, 32); g = r.uniform(.3, .6); L.e(x, y, g, g, (255, 250, 214))
        L.e(50, 11, 5.5, 5.5, (248, 244, 216)); L.e(47.8, 9.8, 4.6, 4.6, (18, 21, 60)); monte([(0, 44), (14, 32), (26, 43), (40, 30), (54, 42), (64, 36)], (24, 30, 72)); suelo((28, 56, 58), (44, 82, 74))
    if l == 'en la nieve':
        monte([(0, 40), (12, 22), (24, 38), (40, 16), (56, 37), (64, 28)], (132, 158, 192)); L.p([(12, 22), (7.5, 29), (11, 28), (13, 31), (16.6, 28)], (250, 252, 255)); L.p([(40, 16), (34, 24.2), (38, 23), (41, 27), (47, 25)], (250, 252, 255)); monte([(0, 48), (20, 41), (44, 48), (64, 42)], (214, 228, 242)); suelo((246, 250, 255), (255, 255, 255))
    if l == 'al atardecer': L.e(45, 40, 10, 10, (255, 222, 104)); monte([(0, 42), (16, 33), (30, 45), (46, 47), (64, 36)], (142, 62, 98)); suelo((96, 52, 54), (150, 78, 60))
    if l == 'en la selva':
        for x, g in ((7, 4), (56, 5), (30, 2.4)): L.l([(x, 0), (x + 1, PISO)], g, (86, 58, 38) if g > 3 else (62, 74, 48))
        for _ in range(46): x, y = r.uniform(0, 64), abs(r.normal(0, 6)); L.e(x, y, 4.6, 2.8, [(28, 120, 62), (42, 146, 70), (20, 96, 58)][r.integers(3)])
        for x in range(0, 66, 4): L.p([(x - 3, PISO + .5), (x, PISO - r.uniform(3, 7)), (x + 3, PISO + .5)], (32, 118, 60))
        suelo((92, 66, 38), (62, 134, 58))
    if l == 'en el pueblo':
        monte([(0, 34), (18, 20), (34, 33), (50, 18), (64, 32)], (130, 152, 148)); L.p([(50, 18), (45, 23.5), (50, 23), (55, 24)], (250, 252, 255))
        for x, y, a in ((3, 38, 17), (25, 41, 13), (43, 37, 18)): L.p([(x, y), (x + a, y), (x + a, PISO), (x, PISO)], (184, 146, 102)); L.p([(x - 2, y), (x + a + 2, y), (x + a / 2, y - 8)], (196, 82, 52)); L.p([(x + a / 2 - 2, PISO), (x + a / 2 + 2, PISO), (x + a / 2 + 2, y + 7), (x + a / 2 - 2, y + 7)], (92, 58, 38))
        suelo((160, 136, 98), (196, 172, 126))
    if l == 'en la cueva':
        L.e(32, 28, 15, 17, (70, 116, 158)); L.e(32, 28, 10, 12, (126, 184, 214)); L.e(32, 28, 5, 6.5, (206, 238, 246))
        for x in range(2, 64, 6): L.p([(x - 3, 0), (x + 3, 0), (x, r.uniform(7, 17))], (74, 108, 142))
        for x in (3, 10, 55, 62): L.p([(x - 4, PISO), (x + 4, PISO), (x, PISO - r.uniform(8, 16))], (52, 80, 112))
        suelo((70, 98, 128), (150, 196, 218))
    return L.fin()[..., :3]
LUGARES = ['de noche', 'en la nieve', 'al atardecer', 'en la selva', 'en el pueblo', 'en la cueva']; FONDOS = {l: _fondo(l) for l in LUGARES}
TODAS = [(p, a, l) for p in PERSONAJES for a in ACCIONES for l in LUGARES]
RESERVADAS = [(p, ACCIONES[(i + 3 * j) % 8], LUGARES[(i + j) % 6]) for i, p in enumerate(PERSONAJES) for j in range(5)]      # 40 que nunca ve al entrenar
ENTRENO = [c for c in TODAS if c not in RESERVADAS]
def crear_video(p, a, l, rng):
    v = np.empty((CUADROS, LADO, LADO, 3), np.float32); izq, piso = LADO - SP, PISO + 3 - SP; vel = rng.uniform(1.7, 2.3); f0 = int(rng.integers(0, 16)); x0 = rng.uniform(4, izq - 4); alto = rng.uniform(5, 12); esp = a == 'camina a la derecha' or (a in ('sube', 'baja', 'salta', 'baila') and rng.random() < .5); copos = rng.uniform(0, LADO, (14, 2)); cv = rng.uniform(1, 1.8, 14)
    if a == 'camina a la derecha': x0 = rng.uniform(0, 3)
    if a in ('camina a la izquierda', 'vuela'): x0 = rng.uniform(izq - 3, izq)
    for t in range(CUADROS):
        x, y, H, k = x0, piso, SPR, (f0 + t) % FASES
        if a == 'camina a la derecha': x = x0 + vel * t
        elif a == 'camina a la izquierda': x = x0 - vel * t
        elif a == 'sube': y = piso - vel * t
        elif a == 'baja': y = 1 + min(piso - 1, vel * t)
        elif a == 'salta': y = piso - 20 * abs(math.sin(math.pi * (t + f0 % 8) / 8))
        elif a == 'vuela': x = x0 - vel * t; y = alto + 4 * math.sin(math.pi * (t + f0) / 7)
        elif a == 'gira': H, k = GIRO, (f0 + t) % 16
        else: H = BAILE; y = piso - 2.5 * abs(math.sin(2 * math.pi * (f0 + t) / FASES))
        s = H[(p, k)]; s = s[:, ::-1] if esp else s; q = FONDOS[l].copy(); xi, yi = int(round(min(max(x, 0), izq))), int(round(min(max(y, 0), piso))); z = q[yi:yi + SP, xi:xi + SP]; z *= 1 - s[..., 3:]; z += s[..., :3]
        if l == 'en la nieve':
            for (cx, cy), g in zip(copos, cv): yy = int(cy + g * t) % PISO; q[yy, int(cx)] = 1
        v[t] = q
    return (v.clip(0, 1) * 255 + .5).astype(np.uint8)
def frase(p, a, l): return f"{ARTICULO.get(p, 'una')} {p} {a} {l}"
