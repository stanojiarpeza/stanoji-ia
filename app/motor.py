"""Motor Mini Veo 2: la red y su vocabulario. Se entrena aparte (Colab/Kaggle); aqui solo genera."""
import math, unicodedata
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
CUADROS, LADO, SP = 16, 32, 12

# ---------------------------------------------------------------- 1. DATOS (dibujados por programa)
PAL = {'B': (245, 235, 215), 'b': (200, 180, 150), 'n': (25, 18, 22), 'm': (225, 60, 140), 'V': (60, 215, 150), 'v': (25, 140, 115), 'O': (255, 205, 40),
       'R': (230, 50, 40), 'c': (175, 110, 70), 'N': (70, 40, 30), 'P': (110, 60, 160), 'Z': (235, 120, 35), 'z': (165, 75, 25), 'W': (250, 250, 250), 'K': (92, 84, 110), 'k': (60, 54, 76), 'p': (225, 130, 120)}
DIBUJOS = {   # cada personaje: 2 dibujos de 12x12, todos miran a la izquierda
 'alpaca': [".B.B........|.BBB........|BnBB........|BBBB........|..BB........|..BB.....BB.|..BBmmmmmBB.|..BBOmOmOBB.|..BBmmmmmBB.|..BBBBBBBB..|..b.b..b.b..|..b.b..b.b..",
            ".B.B........|.BBB........|BnBB........|BBBB........|..BB........|..BB.....BB.|..BBmmmmmBB.|..BBOmOmOBB.|..BBmmmmmBB.|..BBBBBBBB..|..b.b..b.b..|.b...bb...b."],
 'serpiente': ["............|............|............|.VVV........|VOVVV.......|VVVVV...VV..|R..VVV.VVVV.|...vVVVVvVVV|....VVVv..VV|.....vv....V|............|............",
               "............|............|............|............|.VVV........|VOVVV.......|VVVVVV...VV.|R..VVVV.VVVV|....vVVVVvVV|.....vVVv..V|......vv....|............"],
 'pastora': ["...RRRRRR...|..RRRRRRRR..|...NccccN...|...NnccnN...|...NccccN...|..RRmRRmRR..|.RRRRmmRRRR.|.c.RRRRRR.c.|...PPPPPP...|..PPPPPPPP..|..OmOmOmOm..|....n..n....",
             "...RRRRRR...|..RRRRRRRR..|...NccccN...|...NnccnN...|...NccccN...|..RRmRRmRR..|.RRRRmmRRRR.|.c.RRRRRR.c.|...PPPPPP...|..PPPPPPPP..|..OmOmOmOm..|...n....n..."],
 'condor': ["......KKK...|......KKKK..|......kKKK..|......kkKK..|.pp...KkKK..|OpnW.KKKKK..|.ppWKKKKKKK.|...WKKKKKKKK|....KKKKK.KK|.....O.O....|............|............",
            "............|............|............|............|.pp.........|OpnWKKKK....|.ppWKKKKKKK.|...WKKKKKKKK|....KkkKK.KK|.....kKKK...|.....KKKK...|......KK...."],
 'zorro': ["............|............|.Z..Z.......|.ZZZZ.....WW|.ZnZZ....ZZW|WZZZZ...ZZZ.|nWWZZZZZZZ..|..WZZZZZZZ..|...ZZZZZZZ..|...ZWWWWZZ..|...z.z..z.z.|...n.n..n.n.",
           "............|............|.Z..Z.......|.ZZZZ....WW.|.ZnZZ...ZZWW|WZZZZ...ZZZ.|nWWZZZZZZZ..|..WZZZZZZZ..|...ZZZZZZZ..|...ZWWWWZZ..|...z.z..z.z.|..n...nn...n"]}
PERSONAJES = list(DIBUJOS); ARTICULO = {'condor': 'un', 'zorro': 'un'}
ACCIONES = ['camina a la derecha', 'camina a la izquierda', 'sube', 'baja', 'salta', 'vuela']
LUGARES = ['de noche', 'en la nieve', 'al atardecer', 'en la selva']
TODAS = [(p, a, l) for p in PERSONAJES for a in ACCIONES for l in LUGARES]
# 15 combinaciones que NUNCA ve al entrenar: sirven para saber si aprendió o solo memorizó.
RESERVADAS = [(p, ACCIONES[(i + 2 * j) % 6], LUGARES[(i + j) % 4]) for i, p in enumerate(PERSONAJES) for j in range(3)]
ENTRENO = [c for c in TODAS if c not in RESERVADAS]
def sprite(txt, espejo):
    a = np.zeros((SP, SP, 4), np.float32)
    for y, fila in enumerate(txt.split('|')):
        assert len(fila) == SP, fila
        for x, ch in enumerate(fila[::-1] if espejo else fila):
            if ch in PAL: a[y, x] = (*PAL[ch], 1)
    return a
SPR = {(n, k, e): sprite(DIBUJOS[n][k], e) for n in PERSONAJES for k in (0, 1) for e in (False, True)}
def crear_fondo(lugar):
    y = np.linspace(0, 1, LADO)[:, None, None]
    ini, fin, suelo = {'de noche': ((8, 10, 40), (25, 35, 90), (20, 45, 45)), 'en la nieve': ((120, 170, 215), (190, 215, 235), (245, 250, 255)),
                       'al atardecer': ((90, 40, 110), (250, 140, 60), (80, 45, 40)), 'en la selva': ((10, 50, 40), (45, 105, 55), (70, 50, 25))}[lugar]
    f = np.repeat(np.array(ini) * (1 - y) + np.array(fin) * y, LADO, 1).astype(np.float32)
    if lugar == 'de noche':
        for a, b in ((1, 5), (3, 22), (6, 12), (2, 29), (10, 26), (9, 3), (14, 17), (5, 17)): f[a, b] = (255, 255, 210)
        f[2:5, 8:11] = (240, 240, 220); f[2, 8] = f[2, 10] = f[4, 8] = f[4, 10] = f[1, 9]
    if lugar == 'al atardecer':
        for a in range(18, 28):
            for b in range(LADO):
                if (a - 27) ** 2 + (b - 24) ** 2 < 40: f[a, b] = (255, 225, 110)
    if lugar == 'en la selva':
        for b in (4, 5, 26, 27): f[:, b] = (75, 50, 30)
        for a in range(6):
            for b in range(LADO):
                if (a * 3 + b * 5) % 7 < 5 - a: f[a, b] = (35, 140, 50)
    f[LADO - 4:] = suelo; return f
FONDOS = {l: crear_fondo(l) for l in LUGARES}
def crear_video(personaje, accion, lugar, rng):
    f = FONDOS[lugar]; v = np.zeros((CUADROS, LADO, LADO, 3), np.float32); piso, izq = LADO - 4 - SP, LADO - SP
    vel = rng.uniform(1.05, 1.3); fase = rng.integers(0, 4); copos = rng.uniform(0, LADO, (5, 2)); x0, y0 = rng.uniform(1, izq - 1), piso; alto = rng.uniform(3, 6)
    if accion == 'camina a la derecha': x0 = rng.uniform(0, 2)
    if accion in ('camina a la izquierda', 'vuela'): x0 = rng.uniform(izq - 2, izq)
    for t in range(CUADROS):
        x, y = x0, y0
        if accion == 'camina a la derecha': x = x0 + vel * t
        elif accion == 'camina a la izquierda': x = x0 - vel * t
        elif accion == 'sube': y = y0 - vel * t
        elif accion == 'baja': y = vel * t
        elif accion == 'vuela': x = x0 - vel * t; y = alto + 3 * math.sin(math.pi * (t + fase * 2) / 5)
        else: y = piso - 12 * abs(math.sin(math.pi * (t + fase * .5) / 8))
        q = f.copy()
        if lugar == 'en la nieve':
            for cx, cy in copos: q[int(cy + t) % (LADO - 4), int(cx)] = 255
        s = SPR[(personaje, (t // 2) % 2, accion == 'camina a la derecha')]; xi, yi = int(round(min(max(x, 0), izq))), int(round(min(max(y, 0), piso)))
        z = q[yi:yi + SP, xi:xi + SP]; q[yi:yi + SP, xi:xi + SP] = z * (1 - s[..., 3:]) + s[..., :3] * s[..., 3:]; v[t] = q
    return v
def frase(p, a, l): return f"{ARTICULO.get(p, 'una')} {p} {a} {l}"

# ---------------------------------------------------------------- 2. TEXTO
def limpiar(t): return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn').split()
PALABRAS = ['<vacio>'] + sorted({w for c in TODAS for w in limpiar(frase(*c))}); IDX = {w: i for i, w in enumerate(PALABRAS)}; LARGO = 9
def codificar(t):
    raras = [w for w in limpiar(t) if w not in IDX]
    if raras: print('Palabras que no conoce y va a ignorar:', ', '.join(raras))
    ids = [IDX[w] for w in limpiar(t) if w in IDX][:LARGO]; return ids + [0] * (LARGO - len(ids))

# ---------------------------------------------------------------- 3. RED (transformer de difusión)
PT, PE = 2, 4; G = LADO // PE; NF = (CUADROS // PT) * G * G
def posiciones(d):
    r = torch.stack(torch.meshgrid(torch.arange(CUADROS // PT), torch.arange(G), torch.arange(G), indexing='ij'), -1).reshape(-1, 3).float()
    k = d // 6; w = math.pi / 2 * torch.exp(-torch.arange(k) / k * 3.0); e = torch.cat([f(r[:, i:i + 1] * w) for i in range(3) for f in (torch.sin, torch.cos)], -1)
    return F.pad(e, (0, d - e.shape[1]))[None]
class Bloque(nn.Module):
    def __init__(s, d, h):
        super().__init__(); s.h = h; s.n1 = nn.LayerNorm(d, elementwise_affine=False); s.n2 = nn.LayerNorm(d, elementwise_affine=False); s.nq = nn.LayerNorm(d // h); s.nk = nn.LayerNorm(d // h)
        s.qkv = nn.Linear(d, 3 * d); s.sal = nn.Linear(d, d); s.mlp = nn.Sequential(nn.Linear(d, 3 * d), nn.GELU(), nn.Linear(3 * d, d)); s.mod = nn.Linear(d, 6 * d); nn.init.zeros_(s.mod.weight); nn.init.zeros_(s.mod.bias)
    def forward(s, x, c):
        a1, b1, g1, a2, b2, g2 = s.mod(c)[:, None].chunk(6, -1); B, N, D = x.shape
        q, k, v = s.qkv(s.n1(x) * (1 + a1) + b1).view(B, N, 3, s.h, D // s.h).permute(2, 0, 3, 1, 4)
        x = x + g1 * s.sal(F.scaled_dot_product_attention(s.nq(q), s.nk(k), v).transpose(1, 2).reshape(B, N, D)); return x + g2 * s.mlp(s.n2(x) * (1 + a2) + b2)
class MiniVeo(nn.Module):
    def __init__(s, d=240, capas=6, h=6):
        super().__init__(); p = 3 * PT * PE * PE; s.d = d; s.ent = nn.Linear(p, d); s.pos = nn.Parameter(posiciones(d) * .5)
        s.emb = nn.Embedding(len(PALABRAS), d); s.orden = nn.Parameter(torch.randn(1, LARGO, d) * .02); s.txt = nn.Sequential(nn.Linear(d, d), nn.SiLU(), nn.Linear(d, d)); s.tie = nn.Sequential(nn.Linear(d, d), nn.SiLU(), nn.Linear(d, d))
        s.bl = nn.ModuleList(Bloque(d, h) for _ in range(capas)); s.nf = nn.LayerNorm(d, elementwise_affine=False); s.mf = nn.Linear(d, 2 * d); s.fin = nn.Linear(d, p)
        for m in (s.fin, s.mf): nn.init.zeros_(m.weight); nn.init.zeros_(m.bias)
    def forward(s, x, t, ids):      # devuelve su idea del video limpio
        B = len(x); f = x.view(B, CUADROS // PT, PT, G, PE, G, PE, 3).permute(0, 1, 3, 5, 2, 4, 6, 7).reshape(B, NF, -1)
        w = torch.exp(-math.log(1000) * torch.arange(s.d // 2, device=x.device) / (s.d // 2)) * t[:, None] * 100
        pal = s.txt(s.emb(ids) + s.orden); c = s.tie(torch.cat([w.sin(), w.cos()], -1)) + pal.mean(1); h = torch.cat([s.ent(f) + s.pos, pal], 1)
        for b in s.bl: h = b(h, c)
        a, b = s.mf(c)[:, None].chunk(2, -1); f = s.fin(s.nf(h[:, :NF]) * (1 + a) + b).float()
        return f.view(B, CUADROS // PT, G, G, PT, PE, PE, 3).permute(0, 1, 4, 2, 5, 3, 6, 7).reshape(B, CUADROS, LADO, LADO, 3)


@torch.no_grad()
def generar(red, texto, semilla=0, pasos=40, guia=1.2, avance=lambda p: None):
    """Parte de puro ruido y lo limpia en `pasos` pasos, guiado por la frase. Devuelve uint8 [cuadros, alto, ancho, 3]."""
    x = torch.randn(1, CUADROS, LADO, LADO, 3, generator=torch.Generator().manual_seed(semilla)); ids = torch.tensor([codificar(texto)])
    for i in range(pasos):
        con, sin = red(torch.cat([x, x]), torch.full((2,), i / pasos), torch.cat([ids, 0 * ids])).chunk(2)
        x = x + ((sin + guia * (con - sin)) - x) / (pasos - i); avance((i + 1) / pasos)
    return ((x[0].clamp(-1, 1) + 1) * 127.5).round().byte().numpy()
def cargar(ruta):
    red = MiniVeo(); red.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in torch.load(ruta, map_location='cpu', weights_only=True).items()}); return red.eval()
def figura(p): s = SPR[(p, 0, False)].copy(); s[..., 3] *= 255; return s
def fondo(l): return FONDOS[l]
