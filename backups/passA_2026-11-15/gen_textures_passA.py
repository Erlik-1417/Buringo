"""Pass A: deterministic, tileable texture sets for the stylized-realism look (Unity URP/Lit layout).

Run with Blender's bundled Python (it ships numpy) or any Python 3 with numpy:
    blender --background --python-exit-code 1 --python src/gen_textures_passA.py -- --out textures

Outputs per material set (all tile seamlessly; spectral noise is periodic by construction):
    T_<Name>_BaseColor.png  sRGB, RGB
    T_<Name>_Normal.png     linear, OpenGL convention (+Y up), the convention Unity and Blender both use
    T_<Name>_Mask.png       linear RGBA: R metallic, G occlusion, B unused (0), A smoothness (= 1 - roughness)
Atlases (RGBA, sRGB colour + straight alpha):
    T_DecalAtlas_BaseColor.png    4 x 2 cells of localized weathering (runoff, grime, peeled paint ...)
    T_InteriorAtlas_BaseColor.png 2 x 2 cells: two room backdrops, two curtains (alpha-clip)

Array convention: row 0 = UV v = 0 (bottom). write_png() flips to PNG's top-down order.
"""
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

SEED = 20261115


# ---------------------------------------------------------------- helpers

def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def write_png(path, arr):
    arr = np.flipud(np.asarray(arr, dtype=np.float64))
    a = np.clip(np.rint(arr * 255.0), 0, 255).astype(np.uint8)
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    color_type = {1: 0, 3: 2, 4: 6}[c]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, w * c)], axis=1).tobytes()

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def spectral(rng, h, w, beta=2.0, lo=1.0, hi=None, sx=1.0, sy=1.0):
    """Tileable noise, zero mean / unit std. beta: spectral slope. lo: lowest frequency (cycles per tile)
    that keeps full amplitude. sx/sy > 1 stretch features along x / y."""
    fy = np.fft.fftfreq(h)[:, None] * h * sy
    fx = np.fft.fftfreq(w)[None, :] * w * sx
    k = np.sqrt(fx * fx + fy * fy)
    amp = np.maximum(k, lo) ** (-beta / 2.0)
    if hi:
        amp = amp * np.exp(-(k / hi) ** 2)
    amp[0, 0] = 0.0
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((h, w))) * amp))
    return (n - n.mean()) / (n.std() + 1e-12)


def blur(img, sigma):
    h, w = img.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    g = np.exp(-2.0 * np.pi ** 2 * sigma ** 2 * (fx * fx + fy * fy))
    return np.real(np.fft.ifft2(np.fft.fft2(img) * g))


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    t = np.asarray(t)
    if t.ndim == 2 and np.ndim(a) >= 1 and np.shape(a)[-1] == 3:
        t = t[..., None]
    return a + (b - a) * t


def normal_from_height(h, px_m, strength=1.0):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2.0 * px_m)
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2.0 * px_m)
    n = np.dstack([-dx * strength, -dy * strength, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def ao_from_height(h, sigma_px, gain, amount=0.5):
    cav = blur(h, sigma_px) - h
    return 1.0 - amount * np.clip(cav * gain, 0.0, 1.0)


def save_set(out, name, base, height, px_m, rough, metal, normal_strength=1.0, ao_sigma=6.0, ao_gain=300.0):
    write_png(out / f"T_{name}_BaseColor.png", np.clip(base, 0, 1))
    write_png(out / f"T_{name}_Normal.png", normal_from_height(height, px_m, normal_strength))
    ao = ao_from_height(height, ao_sigma, ao_gain)
    metal = np.broadcast_to(metal, rough.shape)
    mask = np.dstack([metal, ao, np.zeros_like(rough), 1.0 - np.clip(rough, 0, 1)])
    write_png(out / f"T_{name}_Mask.png", mask)
    print(f"  T_{name}: base mean {np.round(base.reshape(-1, 3).mean(0), 3)}, rough {rough.mean():.2f}")


def white_dots(rng, n, sigma, lo_thr, hi_thr):
    d = blur(rng.standard_normal((n, n)), sigma)
    d /= d.std()
    return smoothstep(lo_thr, hi_thr, d)


def crack_walk(rng, n, count, steps, start=None, heading=None, spread=0.25):
    m = np.zeros((n, n))
    for _ in range(count):
        x, y = start if start is not None else rng.uniform(0, n, 2)
        ang = heading if heading is not None else rng.uniform(0, 2 * np.pi)
        for _ in range(steps):
            ang += rng.normal(0.0, spread)
            x += np.cos(ang)
            y += np.sin(ang)
            m[int(y) % n, int(x) % n] = 1.0
            m[int(y + 0.5) % n, int(x + 0.5) % n] = 1.0
    return np.clip(blur(m, 0.8) * 5.0, 0.0, 1.0)


# ---------------------------------------------------------------- material sets

def tex_brick(rng, out, n=1024):
    """Brazilian ceramic block (tijolo cerâmico 9x19x29 cm) laid with thick, sloppy cement mortar.
    Tile = 4 blocks x 6 courses = 1.22 x 1.23 m."""
    W, H = 1.22, 1.23
    bl, bh, j = 0.29, 0.19, 0.015
    pu, pv = bl + j, bh + j
    u = (np.arange(n) + 0.5) * (W / n)
    v = (np.arange(n) + 0.5) * (H / n)
    U, V = np.meshgrid(u, v)
    course = np.floor(V / pv).astype(int)
    uu = (U + (course % 2) * pu * 0.5) % W
    col = np.floor(uu / pu).astype(int) % 4
    lu = uu - np.floor(uu / pu) * pu
    lv = V - course * pv
    d = np.minimum(np.minimum(lu, pu - lu), np.minimum(lv, pv - lv))

    jh = j * 0.5 + spectral(rng, n, n, beta=2.2, lo=8) * 0.0022
    brick = smoothstep(jh, jh + 0.004, d)
    ids = course * 4 + col
    tone = rng.uniform(-1, 1, 24)
    hue = rng.uniform(-1, 1, 24)
    # restrained, sun-faded terracotta (pass A review: first try at #B5663F read too orange/saturated)
    c_main, c_red, c_or = hexrgb("#A2644A"), hexrgb("#95563F"), hexrgb("#AE7556")
    hh = hue[ids][..., None]
    bcol = c_main + np.clip(hh, 0, 1) * (c_or - c_main) + np.clip(-hh, 0, 1) * (c_red - c_main)
    low = spectral(rng, n, n, beta=3.0, lo=2)
    fine = spectral(rng, n, n, beta=1.0, lo=40)
    bcol = bcol * (1.0 + 0.06 * tone[ids] + 0.035 * low + 0.02 * fine)[..., None]
    bcol = bcol * (1.0 - 0.07 * smoothstep(0.03, 0.008, d))[..., None]
    grooves = (np.sin(2 * np.pi * lv / 0.016) > 0.75).astype(float)

    mcol = hexrgb("#9B958A") * (1.0 + 0.06 * spectral(rng, n, n, beta=1.5, lo=20))[..., None]
    smear = smoothstep(0.034, 0.012, d) * smoothstep(0.7, 1.5, spectral(rng, n, n, beta=2.2, lo=6))
    m = np.maximum(1.0 - brick, 0.85 * smear)
    base = lerp(bcol, mcol, m)

    h_b = 0.006 * brick + 0.0003 * fine - 0.00015 * grooves * brick
    h_m = 0.0022 + 0.0012 * spectral(rng, n, n, beta=2.0, lo=10)
    h = brick * h_b + (1.0 - brick) * h_m + 0.0007 * smear
    rough = 0.84 * brick + 0.94 * (1.0 - brick)
    rough = np.where(smear > 0.5, 0.92, rough)
    save_set(out, "BrickCeramic", base, h, W / n, rough, 0.0, normal_strength=0.8)


def tex_plaster(rng, out, n=1024):
    """Near-white painted cement plaster, tinted per material (URP Base Color multiplies the map). Tile 2 m."""
    T = 2.0
    low = spectral(rng, n, n, beta=3.2, lo=1.5)
    mid = spectral(rng, n, n, beta=2.0, lo=10, sx=1.8)
    grain = spectral(rng, n, n, beta=0.8, lo=150)
    val = 1.0 + 0.035 * low + 0.012 * mid + 0.012 * grain
    base = hexrgb("#EEEAE2") * val[..., None]
    h = 0.0012 * low + 0.0004 * mid + 0.00012 * grain
    rough = np.clip(0.82 + 0.04 * mid, 0, 1)
    save_set(out, "PlasterPaint", base, h, T / n, rough, 0.0, normal_strength=1.0)


def tex_concrete_cast(rng, out, n=1024):
    """Cast-in-place concrete (slabs, columns, stairs, retaining wall) with faint formwork board lines. Tile 2 m."""
    T = 2.0
    v = (np.arange(n) + 0.5) * (T / n)
    V = np.repeat(v[:, None], n, axis=1)
    low = spectral(rng, n, n, beta=3.0, lo=1.5)
    mid = spectral(rng, n, n, beta=2.0, lo=6)
    grain = spectral(rng, n, n, beta=0.8, lo=200)
    board = np.floor(V / 0.2).astype(int) % 10
    btone = rng.uniform(-1, 1, 10)[board]
    dl = np.abs(((V + 0.1) % 0.2) - 0.1)
    line = smoothstep(0.003, 0.0005, 0.1 - dl)
    pores = white_dots(rng, n, 1.2, 2.4, 2.9)
    val = (1.0 + 0.045 * low + 0.03 * mid + 0.025 * grain + 0.025 * btone) * (1.0 - 0.06 * line) * (1.0 - 0.3 * pores)
    base = hexrgb("#A29D93") * val[..., None]
    h = 0.0008 * low + 0.0004 * btone - 0.0006 * line - 0.0008 * pores + 0.0001 * grain
    rough = np.clip(0.88 + 0.03 * mid, 0, 1)
    save_set(out, "ConcreteCast", base, h, T / n, rough, 0.0)


def tex_concrete_ground(rng, out, n=1024):
    """Poured alley pavement with repair patches and cracks. Tile 3 m."""
    T = 3.0
    low = spectral(rng, n, n, beta=3.0, lo=1.5)
    mid = spectral(rng, n, n, beta=2.0, lo=8)
    grain = spectral(rng, n, n, beta=0.8, lo=150)
    patch = smoothstep(0.9, 1.15, spectral(rng, n, n, beta=3.5, lo=3))
    cracks = crack_walk(rng, n, 7, 420)
    aggr = white_dots(rng, n, 1.0, 2.5, 3.0)
    base = hexrgb("#8E8A82") * (1.0 + 0.07 * low + 0.04 * mid + 0.04 * grain)[..., None]
    base = lerp(base, hexrgb("#A39E94") * (1.0 + 0.03 * mid)[..., None], patch * 0.85)
    base = lerp(base, hexrgb("#B2ACA2"), aggr * 0.5)
    base = base * (1.0 - 0.55 * cracks)[..., None]
    h = 0.0015 * low + 0.0004 * mid + 0.0012 * patch - 0.002 * cracks + 0.0003 * aggr
    rough = np.clip(0.9 - 0.05 * patch, 0, 1)
    save_set(out, "ConcreteGround", base, h, T / n, rough, 0.0)


def tex_dirt(rng, out, n=1024):
    """Packed earth with small stones. Tile 2 m."""
    T = 2.0
    low = spectral(rng, n, n, beta=3.0, lo=2)
    mid = spectral(rng, n, n, beta=1.8, lo=12)
    stones = white_dots(rng, n, 2.2, 2.0, 2.5)
    grit = white_dots(rng, n, 0.8, 2.2, 2.8)
    base = lerp(hexrgb("#77634B"), hexrgb("#5E4D3A"), smoothstep(-1.0, 1.0, low))
    base = base * (1.0 + 0.05 * mid)[..., None]
    base = lerp(base, hexrgb("#9A8B77"), stones * 0.85)
    base = lerp(base, hexrgb("#A0927F"), grit * 0.4)
    h = 0.004 * low + 0.0015 * mid + 0.003 * stones + 0.0005 * grit
    rough = np.full((n, n), 0.95)
    save_set(out, "DirtGround", base, h, T / n, rough, 0.0, ao_gain=150.0)


def tex_metal_painted(rng, out, n=512):
    """Near-white enamel on steel with small chips, tinted per material. Tile 1 m."""
    T = 1.0
    low = spectral(rng, n, n, beta=3.0, lo=2)
    brush = spectral(rng, n, n, beta=1.6, lo=20, sx=4.0)
    chips = smoothstep(1.9, 2.3, spectral(rng, n, n, beta=2.2, lo=12))
    base = hexrgb("#ECE9E2") * (1.0 + 0.03 * low + 0.015 * brush)[..., None]
    base = lerp(base, hexrgb("#4A3427"), chips)
    h = 0.0002 * brush - 0.0003 * chips
    rough = 0.6 + 0.25 * chips
    save_set(out, "MetalPainted", base, h, T / n, rough, 0.0)


def tex_metal_rust(rng, out, n=512):
    """Rusted steel for bars, rebar and bins. Tile 0.5 m."""
    T = 0.5
    a = spectral(rng, n, n, beta=2.5, lo=3)
    b = spectral(rng, n, n, beta=1.5, lo=20)
    pits = white_dots(rng, n, 1.0, 2.4, 2.9)
    base = lerp(hexrgb("#6E3C22"), hexrgb("#8C4E2A"), smoothstep(-1.0, 1.0, a))
    base = lerp(base, hexrgb("#4E2C1C"), smoothstep(0.5, 1.8, b) * 0.7)
    base = base * (1.0 - 0.35 * pits)[..., None]
    h = 0.0004 * a + 0.0002 * b - 0.0004 * pits
    rough = np.full((n, n), 0.85)
    save_set(out, "MetalRust", base, h, T / n, rough, 0.0)


def tex_metal_galvanized(rng, out, n=512):
    """Weathered galvanized steel / corrugated zinc: spangle mottling, white rust, a few rust spots. Tile 1 m."""
    T = 1.0
    spangle = np.round(blur(rng.standard_normal((n, n)), 5.0) / 0.03) * 0.012
    low = spectral(rng, n, n, beta=3.0, lo=2)
    # pass A review: white rust at 0.7 read as camouflage blotches on the balcony panels -> subtler, smaller
    white = smoothstep(1.2, 2.0, spectral(rng, n, n, beta=2.0, lo=8))
    rust = smoothstep(2.2, 2.6, spectral(rng, n, n, beta=2.0, lo=14))
    base = hexrgb("#A7ABAB") * (1.0 + np.clip(spangle, -0.03, 0.03) + 0.03 * low)[..., None]
    base = lerp(base, hexrgb("#BDBDB6"), white * 0.35)
    base = lerp(base, hexrgb("#7A4A2A"), rust)
    metal = np.clip(0.85 - 0.55 * white - 0.85 * rust, 0, 1)
    rough = 0.5 + 0.25 * white + 0.35 * rust
    h = 0.0002 * low - 0.0003 * rust
    save_set(out, "MetalGalvanized", base, h, T / n, rough, metal)


def tex_wood(rng, out, n=512):
    """Sun-greyed vertical planks (crates, makeshift doors). Tile 1 m, 8 planks."""
    T = 1.0
    u = (np.arange(n) + 0.5) / n
    U = np.repeat(u[None, :], n, axis=0)
    plank = np.floor(U * 8).astype(int)
    lu = U * 8 - plank
    gap = smoothstep(0.05, 0.02, np.minimum(lu, 1 - lu))
    grain = spectral(rng, n, n, beta=2.0, lo=4, sy=8.0)
    tone = rng.uniform(-1, 1, 8)[plank]
    base = hexrgb("#7E6B57") * (1.0 + 0.08 * tone + 0.06 * grain)[..., None]
    base = lerp(base, hexrgb("#8E8679"), 0.25 * smoothstep(0.0, 1.5, grain))
    base = lerp(base, hexrgb("#2E2620"), gap)
    h = 0.0004 * grain - 0.003 * gap
    rough = np.full((n, n), 0.85)
    save_set(out, "WoodWeathered", base, h, T / n, rough, 0.0)


# ---------------------------------------------------------------- atlases

def cell_coords(n):
    s = (np.arange(n) + 0.5) / n
    S, Tt = np.meshgrid(s, s)
    return S, Tt


def tex_decal_atlas(rng, out, c=512):
    """4 x 2 cells (cx, cy), cy = 0 is the bottom row in UV space:
    (0,0) runoff streak   (1,0) ground grime band (tiles horizontally)  (2,0) peeled paint  (3,0) rising damp
    (0,1) floor dirt strip (tiles horizontally)  (1,1) crack  (2,1) grime patch  (3,1) rust streak"""
    atlas = np.zeros((2 * c, 4 * c, 4))
    S, Tt = cell_coords(c)
    r = np.sqrt((S - 0.5) ** 2 + (Tt - 0.5) ** 2)
    edge_s = smoothstep(0.0, 0.18, S) * smoothstep(1.0, 0.82, S)

    def put(cx, cy, rgb, alpha):
        rgb = np.broadcast_to(rgb, (c, c, 3))
        atlas[cy * c:(cy + 1) * c, cx * c:(cx + 1) * c, :3] = rgb
        atlas[cy * c:(cy + 1) * c, cx * c:(cx + 1) * c, 3] = np.clip(alpha, 0, 1)

    streak = spectral(rng, c, c, beta=2.2, lo=3, sy=12.0)
    put(0, 0, hexrgb("#3A332B"), smoothstep(-0.3, 1.2, streak) * Tt ** 1.3 * edge_s * 0.8)

    splash = spectral(rng, c, c, beta=2.0, lo=3, sy=3.0)
    put(1, 0, hexrgb("#3D352C"), smoothstep(0.0, 1.0, (1.0 - Tt) * 1.3 - 0.15 + 0.22 * splash) * 0.75
        * smoothstep(1.0, 0.85, Tt))

    blob = spectral(rng, c, c, beta=3.0, lo=2) * 0.35 + (1.0 - 2.4 * r)
    inside = smoothstep(0.0, 0.04, blob)
    rim = inside - smoothstep(0.04, 0.12, blob)
    deep = smoothstep(0.78, 0.84, blob + 0.12 * spectral(rng, c, c, beta=2.0, lo=6))
    rgb = hexrgb("#B9B2A6") * (1.0 + 0.05 * spectral(rng, c, c, beta=2.0, lo=6))[..., None]
    rgb = lerp(rgb, hexrgb("#8E6A55"), deep * 0.8)
    rgb = lerp(rgb, hexrgb("#6E665A"), rim * 0.6)
    put(2, 0, rgb, inside)

    damp_n = spectral(rng, c, c, beta=2.6, lo=2)
    put(3, 0, hexrgb("#4B5042"), smoothstep(0.0, 1.0, (1.0 - Tt) * 1.4 - 0.3 + 0.3 * damp_n) * 0.55 * edge_s)

    dust = spectral(rng, c, c, beta=2.0, lo=3, sx=0.5)
    put(0, 1, hexrgb("#4A3E31"), smoothstep(0.0, 1.0, (1.0 - Tt) * 1.2 - 0.1 + 0.25 * dust) * 0.7
        * smoothstep(1.0, 0.85, Tt))

    crack = crack_walk(rng, c, 2, 480, start=(c * 0.5, c * 0.97), heading=-np.pi / 2, spread=0.22)
    crack = np.maximum(crack, crack_walk(rng, c, 1, 220, start=(c * 0.5, c * 0.55),
                                         heading=-np.pi / 2 - 0.7, spread=0.2))
    put(1, 1, hexrgb("#2B2620"), crack * 0.9)

    gp = spectral(rng, c, c, beta=2.5, lo=2)
    put(2, 1, hexrgb("#433A30"), smoothstep(0.0, 0.9, (1.0 - 2.1 * r) + 0.35 * gp) * 0.45)

    rs = spectral(rng, c, c, beta=2.2, lo=4, sy=14.0)
    put(3, 1, hexrgb("#7A4426"), smoothstep(0.4, 1.6, rs) * Tt ** 1.6 * edge_s * 0.75)

    write_png(out / "T_DecalAtlas_BaseColor.png", atlas)
    print("  T_DecalAtlas: 4x2 cells")


def tex_interior_atlas(rng, out, c=512):
    """2 x 2 cells: (0,0) room A, (1,0) room B, (0,1) half-drawn coral curtain, (1,1) cafe curtain.
    Each room cell keeps a dark strip at s < 0.04 used for the side/floor/ceiling faces of the room box."""
    atlas = np.zeros((2 * c, 2 * c, 4))
    S, Tt = cell_coords(c)
    vign = (0.55 + 0.45 * np.sin(np.pi * S) * np.sin(np.pi * np.clip(Tt * 0.9 + 0.1, 0, 1)))[..., None]
    noise = spectral(rng, c, c, beta=2.5, lo=3)

    def rect(s0, s1, t0, t1):
        return ((S >= s0) & (S <= s1) & (Tt >= t0) & (Tt <= t1)).astype(float)

    def put(cx, cy, rgb, alpha):
        atlas[cy * c:(cy + 1) * c, cx * c:(cx + 1) * c, :3] = np.clip(rgb, 0, 1)
        atlas[cy * c:(cy + 1) * c, cx * c:(cx + 1) * c, 3] = np.clip(alpha, 0, 1)

    # Room A: warm beige wall, wardrobe, framed picture
    rgb = hexrgb("#5B4B3D") * (1.0 + 0.04 * noise)[..., None]
    rgb = lerp(rgb, hexrgb("#3B2F26"), rect(0, 1, 0, 0.22))
    rgb = lerp(rgb, hexrgb("#2E241D"), rect(0.08, 0.38, 0.22, 0.85))
    rgb = lerp(rgb, hexrgb("#7A6A52"), rect(0.55, 0.75, 0.55, 0.72))
    rgb = lerp(rgb, hexrgb("#4D6A6A"), rect(0.57, 0.73, 0.57, 0.70))
    rgb = rgb * vign
    rgb = lerp(rgb, hexrgb("#1A1511"), rect(0, 0.04, 0, 1))
    put(0, 0, rgb, np.ones_like(S))

    # Room B: muted teal wall, bed, shelf, small lamp
    rgb = hexrgb("#43504E") * (1.0 + 0.04 * noise)[..., None]
    rgb = lerp(rgb, hexrgb("#2F2A24"), rect(0, 1, 0, 0.18))
    rgb = lerp(rgb, hexrgb("#6E5F55"), rect(0.45, 0.95, 0.18, 0.36))
    rgb = lerp(rgb, hexrgb("#8C8378"), rect(0.80, 0.93, 0.33, 0.40))
    rgb = lerp(rgb, hexrgb("#33302B"), rect(0.10, 0.35, 0.62, 0.66))
    rgb = lerp(rgb, hexrgb("#B89A62"), rect(0.20, 0.26, 0.40, 0.52))
    rgb = rgb * vign
    rgb = lerp(rgb, hexrgb("#141816"), rect(0, 0.04, 0, 1))
    put(1, 0, rgb, np.ones_like(S))

    # Curtain A: coral/cream stripes with folds, drawn to the left and a narrow panel on the right
    stripe = (np.sin(2 * np.pi * S / 0.12) > 0.2).astype(float)
    fold = 0.78 + 0.22 * np.sin(2 * np.pi * S * 9 + 0.6 * noise)
    rgb = lerp(hexrgb("#B86B56"), hexrgb("#DCC9AC"), stripe) * fold[..., None]
    alpha = ((S < 0.42 + 0.03 * np.sin(Tt * 9)) | (S > 0.87)).astype(float)
    put(0, 1, rgb, alpha)

    # Curtain B: cream cafe curtain on the lower 60 % with a scalloped hem
    fold = 0.82 + 0.18 * np.sin(2 * np.pi * S * 14)
    rgb = hexrgb("#D9D5CA") * fold[..., None]
    alpha = (Tt < 0.6 + 0.02 * np.sin(S * 2 * np.pi * 10)).astype(float)
    put(1, 1, rgb, alpha)

    write_png(out / "T_InteriorAtlas_BaseColor.png", atlas)
    print("  T_InteriorAtlas: 2x2 cells")


GENERATORS = [tex_brick, tex_plaster, tex_concrete_cast, tex_concrete_ground, tex_dirt,
              tex_metal_painted, tex_metal_rust, tex_metal_galvanized, tex_wood,
              tex_decal_atlas, tex_interior_atlas]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else Path("textures")
    out.mkdir(parents=True, exist_ok=True)
    print(f"PASS_A_TEXTURES seed={SEED} out={out.resolve()}")
    for i, gen in enumerate(GENERATORS):
        gen(np.random.default_rng(SEED + i), out)
    files = sorted(p.name for p in out.glob("T_*.png"))
    print(f"PASS_A_TEXTURES wrote {len(files)} files")


if __name__ == "__main__":
    main()
