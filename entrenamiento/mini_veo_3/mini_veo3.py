"""
MINI VEO 3: texto a video desde cero. 64x64, 16 cuadros, 8 personajes, 8 acciones, 6 lugares.
  torchrun --nproc_per_node=2 mini_veo3.py entrenar HORAS TOTAL   -> entrena HORAS en esta sesion; TOTAL = horas de todo el plan
"""
import json, math, os, random, sys, time, unicodedata
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from dibujos3 import ACCIONES, ARTICULO, CUADROS, ENTRENO, LADO, LUGARES, PERSONAJES, RESERVADAS, TODAS, crear_video, frase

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
def generar(red, textos, pasos=30, guia=1.2, semilla=0, dev='cpu', avance=lambda p: None):
    x = torch.randn(len(textos), CUADROS, LADO, LADO, 3, generator=torch.Generator().manual_seed(semilla)).to(dev); ids = torch.tensor([codificar(t) for t in textos]).to(dev)
    for i in range(pasos):
        t = torch.full((2 * len(x),), i / pasos, device=dev)
        with torch.autocast('cuda', dtype=torch.float16, enabled=dev != 'cpu'): con, sin = red(torch.cat([x, x]), t, torch.cat([ids, 0 * ids])).chunk(2)
        x = x + ((sin + guia * (con - sin)) - x) / (pasos - i); avance((i + 1) / pasos)
    return ((x.clamp(-1, 1).cpu() + 1) * 127.5).round().byte().numpy()
def cargar(ruta, dev='cpu'): red = MiniVeo3(); red.load_state_dict({k: v.float() for k, v in torch.load(ruta, map_location='cpu').items()}); return red.to(dev).eval()

def entrenar(horas, total, lote=16, variantes=50):
    import torch.distributed as dist
    rk, mundo = int(os.environ.get('RANK', 0)), int(os.environ.get('WORLD_SIZE', 1)); gpu = torch.cuda.is_available(); dev = f'cuda:{rk}' if gpu else 'cpu'; jefe = rk == 0
    if mundo > 1: dist.init_process_group('nccl' if gpu else 'gloo')
    torch.manual_seed(0); red = MiniVeo3().to(dev); prom = MiniVeo3().to(dev); prom.load_state_dict(red.state_dict()); opt = torch.optim.AdamW(red.parameters(), lr=1e-3, weight_decay=.01, fused=gpu); esc = torch.amp.GradScaler('cuda', enabled=gpu); paso, antes, hist = 0, 0., []
    if os.path.exists('estado3.pt'): e = torch.load('estado3.pt', map_location=dev); red.load_state_dict(e['red']); prom.load_state_dict(e['prom']); opt.load_state_dict(e['opt']); esc.load_state_dict(e['esc']); paso, antes, hist = e['paso'], e['horas'], e['hist']; jefe and print(f'Continúo desde la hora {antes:.2f}', flush=True)
    ddp = nn.parallel.DistributedDataParallel(red, device_ids=[rk] if gpu else None) if mundo > 1 else red
    if jefe: print(f'Parámetros: {sum(p.numel() for p in red.parameters()):,} | equipos: {mundo} x {dev} | combinaciones: {len(ENTRENO)} de {len(TODAS)} | dibujando...', flush=True)
    rng = np.random.default_rng(1000 * rk + paso); V = torch.from_numpy(np.stack([crear_video(*c, rng) for c in ENTRENO for _ in range(variantes)])).to(dev); T = torch.tensor([codificar(frase(*c)) for c in ENTRENO]).to(dev); torch.manual_seed(77 + rk + paso)
    t0 = time.time(); guardado = t0; ac = torch.zeros((), device=dev); sig = torch.zeros(1, dtype=torch.float64, device=dev)
    def guardar(ya): torch.save({k: v.half() for k, v in prom.state_dict().items()}, 'mini_veo3.pt'); torch.save(dict(red=red.state_dict(), prom=prom.state_dict(), opt=opt.state_dict(), esc=esc.state_dict(), paso=paso, horas=ya, hist=hist), 'estado3.tmp'); os.replace('estado3.tmp', 'estado3.pt')
    while True:
        if paso % 10 == 0 or not sig[0]:
            sig[0] = max(1e-9, (time.time() - t0) / 3600)
            if mundo > 1: dist.broadcast(sig, 0)
        ses = sig.item(); ya = antes + ses
        if ses >= horas: break
        for gr in opt.param_groups: gr['lr'] = 1e-3 * min(1, (paso + 1) / 1000) * (.5 + .5 * math.cos(math.pi * min(1, ya / total))) + 1e-5
        i = torch.randint(len(V), (lote,), device=dev); v = V[i].float() / 127.5 - 1; ids = T[i // variantes] * (torch.rand(lote, 1, device=dev) > .1); t = torch.where(torch.rand(lote, device=dev) < .25, torch.rand(lote, device=dev), torch.sigmoid(torch.randn(lote, device=dev) - .4)); m = t.view(-1, 1, 1, 1, 1); xt = (1 - m) * torch.randn_like(v) + m * v
        dif = (v - v.median(1, keepdim=True).values).abs().amax(-1, keepdim=True); peso = 1 + 4 * (dif > .12).float()
        with torch.autocast('cuda', dtype=torch.float16, enabled=gpu): limpio = ddp(xt, t, ids)
        perdida = (peso * ((limpio - v) / (1 - m).clamp(min=.05)) ** 2).mean() / peso.mean()
        opt.zero_grad(); esc.scale(perdida).backward(); esc.unscale_(opt); nn.utils.clip_grad_norm_(red.parameters(), 1.); esc.step(opt); esc.update(); paso += 1; ac += perdida.detach()
        with torch.no_grad(): torch._foreach_lerp_(list(prom.parameters()), list(red.parameters()), 1 - min(.9995, paso / (paso + 10)))
        if paso % 250 == 0:
            hist.append((paso, ac.item() / 250)); ac.zero_(); jefe and print(f'paso {paso:6d} | error {hist[-1][1]:.4f} | {ya * 60:.1f} min', flush=True)
        if jefe and time.time() - guardado > 600: guardar(ya); guardado = time.time()
    if jefe: guardar(antes + horas); print('LISTO', paso, flush=True)
    if mundo > 1: dist.barrier(); dist.destroy_process_group()
if __name__ == '__main__' and sys.argv[1:2] == ['entrenar']: entrenar(float(sys.argv[2]), float(sys.argv[3]))
