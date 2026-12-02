"""TriSpray S 'nod' concept form (from the form-explorer page), rebuilt as a solid.

Plan section = the W56 soft triangle scaled separately toward the nozzle (+X), the back (-X)
and the sides (Y). Heights in mm. Defaults = the page's defaults:
nod strength 1.75, waist in 8 (nozzle side) / 7.5 (back), rim angle 10 deg.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import TriSprayWorksLikeS_Slant10 as T            # W56 outline + internals for the fit check

# ---- concept parameters (page defaults) ----
K, IN_F, IN_B, ANG = 1.75, 8.0, 7.5, 10.0
ZC, ZW, RT, RING_H = 120.0, 155.0, 7.0, 17.7
Z_MID = 200.0                                      # page centres the slanted top on 200
B = dict(f=28.9, r=25.5, w=28.0)
COL = (28.9 * 1.04, 25.5 * 1.04, 28.0 * 1.04)
HEAD = (30.0, 24.6, 27.4)
WSIDE = 23.5

def lerp(a, b, k): return a + k * (b - a)
def ss(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)

def form(k=K, inf=IN_F, inb=IN_B, ang=ANG, z_mid=Z_MID):
    k1 = min(k, 1.0)
    C = [lerp(b, c, k1) for b, c in zip((B['f'], B['r'], B['w']), COL)]
    W = [C[0] - inf, C[1] - inb, max(14.0, lerp(B['w'], WSIDE, k))]
    Hh = [min(C[i] - 0.1, lerp(b, h, k1)) for i, (b, h) in enumerate(zip((B['f'], B['r'], B['w']), HEAD))]
    span = Hh[0] + Hh[1]
    dz = math.tan(math.radians(ang)) * span
    zF, zR = z_mid + dz / 2, z_mid - dz / 2
    top = lambda x: zR + (zF - zR) * (x + Hh[1]) / span
    return C, W, Hh, top, zF, zR

def wall(z, c, w, hd, zl):
    if z <= ZC: return c
    if z <= ZW: return c + (w - c) * ss((z - ZC) / (ZW - ZC))
    return w + (hd - w) * ss((z - ZW) / (zl - ZW))

# base outline (W56) with outward normals
BASE = np.array(T.raw_outline(T.RV, T.CROWN, T.CORNER_R, 0.0, 0.8))
BF, BR, BW = BASE[:, 0].max(), -BASE[:, 0].min(), np.abs(BASE[:, 1]).max()

def section(fx, rx, wy, pts=BASE):
    """Anisotropic scale of the outline: +X by fx, -X by rx, Y by wy (half sizes, mm)."""
    sx = np.where(pts[:, 0] > 0, fx / BF, rx / BR)
    return np.stack([pts[:, 0] * sx, pts[:, 1] * wy / BW], 1)

def normals(P):
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    n = np.stack([t[:, 1], -t[:, 0]], 1)
    return n / np.linalg.norm(n, axis=1)[:, None]

def offset(P, d):
    """Inward offset by d along vertex normals (fine for these smooth convex sections)."""
    return P - d * normals(P)

def sec_at(z, i_cols, C, W, Hh, zl):
    """Section points at height z (column i uses its own head-top height zl[i])."""
    out = np.zeros((len(BASE), 2))
    for i in i_cols:
        pass
    return out

def build(k=K, inf=IN_F, inb=IN_B, ang=ANG, z_mid=Z_MID, d=0.0, z0=0.0, roll=True):
    """Mesh of the form (or its inner wall when d > 0, without the roll)."""
    C, W, Hh, top, zF, zR = form(k, inf, inb, ang, z_mid)
    n = len(BASE)
    headP = section(*Hh)
    topz = np.array([top(x) for x in headP[:, 0]])
    zl = topz - RT
    def ring(z_per_col):
        pts = np.zeros((n, 2))
        for i in range(n):
            z = z_per_col[i]
            fx = wall(z, C[0], W[0], Hh[0], zl[i]); rx = wall(z, C[1], W[1], Hh[1], zl[i]); wy = wall(z, C[2], W[2], Hh[2], zl[i])
            pts[i] = section(fx, rx, wy, BASE[i:i + 1])[0]
        return pts
    rows = []
    zs = [z0] + list(np.arange(max(z0, 0) + 2.5, ZW, 2.5)) + [ZW]
    for z in zs:
        P = ring(np.full(n, z)); P = offset(P, d) if d else P
        rows.append(np.c_[P, np.full(n, z)])
    for t in np.linspace(0, 1, 17)[1:]:
        zc = ZW + (zl - ZW) * t
        P = ring(zc); P = offset(P, d) if d else P
        rows.append(np.c_[P, zc])
    if roll:
        nh = normals(headP)
        for a in np.linspace(0, math.pi / 2, 11)[1:]:
            P = headP - RT * (1 - math.cos(a)) * nh
            rows.append(np.c_[P, zl + RT * math.sin(a)])
    else:
        rows.append(np.c_[offset(headP, d) if d else headP, topz])
    V = np.vstack(rows + [[[0, 0, z0]], [[0, 0, top(0.0)]]])
    R = len(rows); F = []
    for kk in range(R - 1):
        for i in range(n):
            a, b = kk * n + i, kk * n + (i + 1) % n
            c, e = (kk + 1) * n + (i + 1) % n, (kk + 1) * n + i
            F += [(a, b, c), (a, c, e)]
    cb, ct = R * n, R * n + 1
    F += [(cb, (i + 1) % n, i) for i in range(n)]
    F += [(ct, (R - 1) * n + i, (R - 1) * n + (i + 1) % n) for i in range(n)]
    return V, np.array(F), dict(C=C, W=W, H=Hh, zF=zF, zR=zR)

def fit_report(k=K, inf=IN_F, inb=IN_B, ang=ANG, z_mid=Z_MID, shift=None):
    """Gap (mm) from the 2 mm inner wall to each internal part. Internals are placed as in the
    10-degree works-like version, moved up by `shift` (default: so its top matches this form)."""
    C, W, Hh, top, zF, zR = form(k, inf, inb, ang, z_mid)
    if shift is None:
        shift = zF - T.H_MAX
    out = []
    for name, z0, z1, r in T.inner_envelope():
        worst = (1e9, 0)
        for z in np.linspace(z0, z1, 25):
            z += shift
            fx = wall(z, C[0], W[0], Hh[0], min(top(Hh[0]), top(-Hh[1])) - RT)
            rx = wall(z, C[1], W[1], Hh[1], min(top(Hh[0]), top(-Hh[1])) - RT)
            wy = wall(z, C[2], W[2], Hh[2], min(top(Hh[0]), top(-Hh[1])) - RT)
            inner = offset(section(fx, rx, wy), T.WALL)
            g = T.dist_to_outline(T.E, 0.0, [tuple(p) for p in inner]) - r
            worst = min(worst, (g, z))
        out.append((name, worst[0], worst[1]))
    return out, shift

if __name__ == '__main__':
    V, F, info = build()
    print({k: (np.round(v, 2).tolist() if isinstance(v, list) else round(v, 1)) for k, v in info.items()})
    print('size', np.ptp(V, 0).round(1))
    T._write_stl(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'concept_form.stl'), _m := None) if False else None
    import struct
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'concept_form.stl')
    with open(p, 'wb') as f:
        f.write(b'concept'.ljust(80, b' ')); f.write(struct.pack('<I', len(F)))
        for a, b, c in F:
            nn = np.cross(V[b] - V[a], V[c] - V[a]); nn = nn / (np.linalg.norm(nn) or 1)
            f.write(struct.pack('<12fH', *nn, *V[a], *V[b], *V[c], 0))
    rep, sh = fit_report()
    print('internals moved up %.1f mm to match this top' % sh)
    for name, g, z in rep:
        print('  %-26s gap %6.2f mm at z %.0f' % (name, g, z))
