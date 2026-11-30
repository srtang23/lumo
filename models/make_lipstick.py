"""Lumo 'lipstick' form: soft-triangle column with a slanted, rounded top.

Cross-section is a rounded isosceles triangle (flat face at the back, apex at
the front). Side view: back edge vertical, front edge leans in, top slopes up
toward the front. Front view: symmetric taper with a domed-looking top.
Built as (convex core) Minkowski-sum (ball of radius RHO), so every edge gets
the same soft rounding; meshed as a convex hull (needs numpy + scipy).

    python3 models/make_lipstick.py   -> models/forms/16_lipstick_55.stl
"""
import math, os
import numpy as np
from scipy.spatial import ConvexHull
from make_bottle import write_stl

# ---- Parameters (mm) ---------------------------------------------------------
H      = 200.0   # overall height (highest point of the slanted top)
D_BASE = 55.0    # base width and depth (W x D footprint)
D_TOP  = 38.0    # width near the top (taper)
CURVE  = 1.8     # taper curvature: 1 = straight, >1 = full body that eases in near the top
R_TRI  = 20.0    # corner radius of the triangle cross-section (bigger = softer)
DROP   = 20.0    # how much lower the back of the top is than the front
RHO    = 12.0    # edge rounding radius (all edges)
N_DIR  = 40000   # sampling density of the rounded surface
# -----------------------------------------------------------------------------

R0 = D_BASE / 2
S1 = D_TOP / D_BASE                           # scale of the section at z = H
BACK = np.array([0.0, -R0])                   # back face stays at y = -R0
# core triangle at the base (the R_TRI rounding is added around it)
TRI = np.array([(-(R0 - R_TRI), -R0 + R_TRI), (R0 - R_TRI, -R0 + R_TRI),
                (0.0, R0 - R_TRI)])

def scale(z):
    return 1 + (S1 - 1) * (max(z, 0) / H) ** CURVE

def core_points(n=256):
    """Vertices of the inner convex core (outer shape shrunk by RHO)."""
    y_front_top = -R0 + S1 * D_BASE
    s = DROP / (S1 * D_BASE)                  # slope of the top plane (dz/dy)
    lift = RHO * math.sqrt(1 + s * s)         # move plane down by RHO along its normal
    plane = lambda y: H - s * (y_front_top - y) - lift
    pts = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        u = np.array([math.cos(t), math.sin(t)])
        vi = np.argmax(TRI @ u)               # support vertex for this normal
        def P(z):
            k = scale(z)
            return BACK + k * (TRI[vi] - BACK) + (R_TRI * k - RHO) * u
        # top: bisect for where this generator meets the (offset) top plane
        lo, hi = RHO, H
        for _ in range(50):
            mid = (lo + hi) / 2
            if mid < plane(P(mid)[1]): lo = mid
            else: hi = mid
        for z in np.linspace(RHO, lo, 48):   # curved side -> sample it
            pts.append((*P(z), z))
    return np.array(pts)

def fib_sphere(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)

def build():
    K = core_points()
    dirs = fib_sphere(N_DIR)
    sup = K[np.argmax(dirs @ K.T, axis=1)]
    P = sup + RHO * dirs
    # snap to exact target size
    lo, hi = P.min(0), P.max(0)
    P[:, :2] -= (lo[:2] + hi[:2]) / 2
    P[:, :2] *= D_BASE / (hi[:2] - lo[:2])
    P[:, 2] = (P[:, 2] - lo[2]) * H / (hi[2] - lo[2])
    hull = ConvexHull(P)
    used = np.unique(hull.simplices)
    remap = -np.ones(len(P), int); remap[used] = np.arange(len(used))
    V = P[used]; F = remap[hull.simplices]
    c = V.mean(0)                              # orient outward
    for i, (a, b, d) in enumerate(F):
        if np.dot(np.cross(V[b] - V[a], V[d] - V[a]), V[a] - c) < 0:
            F[i] = (a, d, b)
    return V, F

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    V, F = build()
    write_stl(os.path.join(here, "forms", "16_lipstick_55.stl"), V, F)
    print("size", np.ptp(V, 0).round(2), len(F), "tris")
