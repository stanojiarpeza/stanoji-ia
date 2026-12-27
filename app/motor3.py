"""Motor Mini Veo 3: 64x64, 8 personajes, 8 acciones y 6 lugares. Se entrena aparte (Kaggle); aqui solo genera."""
import math, unicodedata
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from dibujos3 import ACCIONES, ARTICULO, CUADROS, FONDOS, LADO, LUGARES, PERSONAJES, SP, SPR, TODAS, frase

def limpiar(t): return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn').split()
PALABRAS = ['<vacio>'] + sorted({w for c in TODAS for w in limpiar(frase(*c))}); IDX = {w: i for i, w in enumerate(PALABRAS)}; LARGO = 9
def codificar(t): ids = [IDX[w] for w in limpiar(t) if w in IDX][:LARGO]; return ids + [0] * (LARGO - len(ids))

PT, PE = 2, 4; G = LADO // PE; NT = CUADROS // PT; NF = NT * G * G
def posiciones(d):
    r = torch.stack(torch.meshgrid(torch.arange(NT), torch.arange(G), torch.arange(G), indexing='ij'), -1).reshape(-1, 3).float(); k = d // 6; w = math.pi / 2 * torch.exp(-torch.arange(k) / k * 4.0)
    e = torch.cat([f(r[:, i:i + 1] * w) for i in range(3) for f in (torch.sin, torch.cos)], -1); return F.pad(e, (0, d - e.shape[1]))[None]
class Bloque(nn.Module):
    def __init__(s, d, h):
        super().__init__(); s.h = h; s.n1 = nn.LayerNorm(d, elementwise_affine=False); s.n2 = nn.LayerNorm(d, elementwise_affine=False); s.nq = nn.LayerNorm(d // h); s.nk = nn.LayerNorm(d // h)
        s.qkv = nn.Linear(d, 3 * d); s.sal = nn.Linear(d, d); s.mlp = nn.Sequential(nn.Linear(d, 3 * d), nn.GELU(), nn.Linear(3 * d, d)); s.mod = nn.Linear(d, 6 * d); nn.init.zeros_(s.mod.weight); nn.init.zeros_(s.mod.bias)
    def forward(s, x, c):
        a1, b1, g1, a2, b2, g2 = s.mod(c)[:, None].chunk(6, -1); B, N, D = x.shape; q, k, v = s.qkv(s.n1(x) * (1 + a1) + b1).view(B, N, 3, s.h, D // s.h).permute(2, 0, 3, 1, 4)
        x = x + g1 * s.sal(F.scaled_dot_product_attention(s.nq(q), s.nk(k), v).transpose(1, 2).reshape(B, N, D)); return x + g2 * s.mlp(s.n2(x) * (1 + a2) + b2)
class MiniVeo3(nn.Module):
    def __init__(s, d=320, capas=8, h=5):
        super().__init__(); p = 3 * PT * PE * PE; s.d = d; s.ent = nn.Linear(p, d); s.pos = nn.Parameter(posiciones(d) * .5); s.emb = nn.Embedding(len(PALABRAS), d); s.orden = nn.Parameter(torch.randn(1, LARGO, d) * .02)
        s.txt = nn.Sequential(nn.Linear(d, d), nn.SiLU(), nn.Linear(d, d)); s.tie = nn.Sequential(nn.Linear(d, d), nn.SiLU(), nn.Linear(d, d)); s.bl = nn.ModuleList(Bloque(d, h) for _ in range(capas)); s.nf = nn.LayerNorm(d, elementwise_affine=False); s.mf = nn.Linear(d, 2 * d); s.fin = nn.Linear(d, p)
        s.suave = nn.Sequential(nn.Conv2d(3, 32, 3, padding=1), nn.GELU(), nn.Conv2d(32, 32, 3, padding=1), nn.GELU(), nn.Conv2d(32, 3, 3, padding=1))      # repasa los bordes entre bloques
        for m in (s.fin, s.mf, s.suave[-1]): nn.init.zeros_(m.weight); nn.init.zeros_(m.bias)
    def forward(s, x, t, ids):      # devuelve su idea del video limpio
        B = len(x); f = x.view(B, NT, PT, G, PE, G, PE, 3).permute(0, 1, 3, 5, 2, 4, 6, 7).reshape(B, NF, -1); w = torch.exp(-math.log(1000) * torch.arange(s.d // 2, device=x.device) / (s.d // 2)) * t[:, None] * 100
        pal = s.txt(s.emb(ids) + s.orden); c = s.tie(torch.cat([w.sin(), w.cos()], -1)) + pal.mean(1); h = torch.cat([s.ent(f) + s.pos, pal], 1)
        for b in s.bl: h = b(h, c)
        a, b = s.mf(c)[:, None].chunk(2, -1); f = s.fin(s.nf(h[:, :NF]) * (1 + a) + b); y = f.view(B, NT, G, G, PT, PE, PE, 3).permute(0, 1, 4, 2, 5, 3, 6, 7).reshape(B * CUADROS, LADO, LADO, 3).permute(0, 3, 1, 2)
        return (y + s.suave(y)).permute(0, 2, 3, 1).reshape(B, CUADROS, LADO, LADO, 3).float()

@torch.no_grad()
def generar(red, texto, semilla=0, pasos=24, guia=1.2, avance=lambda p: None):
    """Parte de puro ruido y lo limpia en `pasos` pasos, guiado por la frase. Devuelve uint8 [cuadros, alto, ancho, 3]."""
    x = torch.randn(1, CUADROS, LADO, LADO, 3, generator=torch.Generator().manual_seed(semilla)); ids = torch.tensor([codificar(texto)])
    for i in range(pasos):
        con, sin = red(torch.cat([x, x]), torch.full((2,), i / pasos), torch.cat([ids, 0 * ids])).chunk(2)
        x = x + ((sin + guia * (con - sin)) - x) / (pasos - i); avance((i + 1) / pasos)
    return ((x[0].clamp(-1, 1) + 1) * 127.5).round().byte().numpy()
def cargar(ruta): red = MiniVeo3(); red.load_state_dict({k: v.float() for k, v in torch.load(ruta, map_location='cpu', weights_only=True).items()}); return red.eval()
def figura(p): s = SPR[(p, 0)].copy(); s[..., :3] /= np.maximum(s[..., 3:], 1e-3); return s * 255
def fondo(l): return FONDOS[l] * 255
