"""
TriSpray S - looks-like SILHOUETTE only (outer shape, one solid).

Based on the plan shape of TriSprayWorksLikeS.py (soft triangle W56, R22 corners,
crown 1.5, nozzle corner toward +X, 200 mm tall) with two changes:
  * curved sides: the plan outline is scaled with height along a smooth barrel
    curve (fullest at Z_FULL), so the sides are not straight lines top to bottom;
  * slightly slanted top: the top face rises TOP_DROP mm toward the nozzle corner.
No internals (bottle cavity, top module, button, base ring...).

Two ways to run the same geometry:
  * Fusion 360: Scripts and Add-Ins -> run this file on a NEW, EMPTY design.
  * Plain Python 3 + numpy + scipy:  python3 TriSpraySilhouette.py
      -> writes TriSpraySilhouette.stl next to this file (for checking / printing).

Axes: Z up, z = 0 is the bottom. O (x = y = 0) is the centre of the triangle.
"""
import math
import os
import traceback

try:
    import adsk.core
    import adsk.fusion
except ImportError:          # running outside Fusion (STL export)
    adsk = None

# =====================================================================
# PARAMETERS  (mm)
# =====================================================================
# --- plan outline (same as TriSprayWorksLikeS / looks-like sample A) ---
WIDTH = 56.0              # max width (at Z_FULL)
CORNER_R = 22.0
CROWN = 1.5
OUTLINE_STEP = 1.5        # fit-point spacing of the outline splines

# --- height + silhouette ---
H = 200.0                 # highest point of the slanted top
Z_FULL = 75.0             # height where the body is fullest (scale 1.0)
SCALE_BASE = 0.95         # outline scale at the bottom (z = 0)
SCALE_TOP = 0.86          # outline scale at the top (z = H)
TOP_DROP = 6.0            # top face is this much lower at the back than at the nozzle corner
BASE_R = 3.0              # rounding of the bottom edge
TOP_R = 4.0               # rounding of the top edge
N_SECTIONS = 11           # loft sections in Fusion

# =====================================================================
# plan geometry (pure Python) -- copied from TriSprayWorksLikeS.py
# =====================================================================
U = [(math.cos(math.radians(120.0 * j)), math.sin(math.radians(120.0 * j))) for j in range(3)]


def _tri(rv, crown):
    V = [(rv * u[0], rv * u[1]) for u in U]
    s = max(crown, 0.01)
    C = []
    for j in range(3):
        A, B = V[j], V[(j + 1) % 3]
        M = ((A[0] + B[0]) / 2.0, (A[1] + B[1]) / 2.0)
        mlen = math.hypot(*M)
        n = (M[0] / mlen, M[1] / mlen)
        c = math.hypot(A[0] - B[0], A[1] - B[1])
        rf = (c * c / 4.0 + s * s) / (2.0 * s)
        C.append((M[0] - n[0] * (rf - s), M[1] - n[1] * (rf - s)))
    return C, rf


def _unwrap(a0, a1):
    while a1 < a0:
        a1 += 2.0 * math.pi
    while a1 - a0 > 2.0 * math.pi:
        a1 -= 2.0 * math.pi
    return a1


def raw_outline(rv, crown, corner_r, d, step=OUTLINE_STEP):
    """Closed CCW point list of the rounded crowned triangle offset inward by d."""
    C, rf = _tri(rv, crown)
    r = max(corner_r, d + 0.5)
    q = r - d
    rfi = rf - r
    if rv / 2.0 + max(crown, 0.0) <= r + 1.0:
        raise ValueError('corner radius too large for this triangle')
    P = []
    for j in range(3):
        u = U[j]
        cx, cy = C[j]
        b = u[0] * cx + u[1] * cy
        t = b + math.sqrt(b * b - (cx * cx + cy * cy) + rfi * rfi)
        P.append((t * u[0], t * u[1]))
    pts = []
    for j in range(3):
        pj = P[j]
        ca, cb = C[(j - 1) % 3], C[j]
        a0 = math.atan2(pj[1] - ca[1], pj[0] - ca[0])
        a1 = _unwrap(a0, math.atan2(pj[1] - cb[1], pj[0] - cb[0]))
        n = max(2, int(math.ceil(q * (a1 - a0) / step)))
        for k in range(n):
            th = a0 + (a1 - a0) * k / float(n)
            pts.append((pj[0] + q * math.cos(th), pj[1] + q * math.sin(th)))
        pk = P[(j + 1) % 3]
        rr = rfi + q
        b0 = math.atan2(pj[1] - cb[1], pj[0] - cb[0])
        b1 = _unwrap(b0, math.atan2(pk[1] - cb[1], pk[0] - cb[0]))
        n = max(2, int(math.ceil(rr * (b1 - b0) / step)))
        for k in range(n):
            th = b0 + (b1 - b0) * k / float(n)
            pts.append((cb[0] + rr * math.cos(th), cb[1] + rr * math.sin(th)))
    return pts


def _width(rv):
    return 2.0 * max(abs(p[1]) for p in raw_outline(rv, CROWN, CORNER_R, 0.0, 0.5))


def solve_rv(width):
    lo, hi = 10.0, 120.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        try:
            w = _width(mid)
        except ValueError:
            w = 0.0
        if w < width:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


RV = solve_rv(WIDTH)
OUTLINE = raw_outline(RV, CROWN, CORNER_R, 0.0)          # full-size plan outline
XMAX = max(p[0] for p in OUTLINE)                        # nozzle corner apex
XMIN = min(p[0] for p in OUTLINE)                        # back face


# =====================================================================
# silhouette: scale(z) and the slanted top
# =====================================================================
def scale(z):
    """Smooth barrel: 1.0 at Z_FULL, SCALE_BASE at 0, SCALE_TOP at H (parabola each side)."""
    if z <= Z_FULL:
        t = (Z_FULL - z) / Z_FULL
        return 1.0 - (1.0 - SCALE_BASE) * t * t
    t = (z - Z_FULL) / (H - Z_FULL)
    return 1.0 - (1.0 - SCALE_TOP) * t * t


def section(z):
    s = scale(z)
    return [(s * x, s * y) for x, y in OUTLINE]


def top_z(x):
    """Height of the slanted top plane at plan position x (high at the nozzle corner)."""
    s = scale(H)
    x0, x1 = XMIN * s, XMAX * s
    return H - TOP_DROP * (x1 - x) / (x1 - x0)


# =====================================================================
# Fusion build
# =====================================================================
def cm(v):
    return v / 10.0


def VI(v_mm):
    return adsk.core.ValueInput.createByReal(cm(v_mm))


def _sketch_on(comp, z):
    pl = comp.xYConstructionPlane
    if abs(z) > 1e-9:
        pi = comp.constructionPlanes.createInput()
        pi.setByOffset(pl, VI(z))
        pl = comp.constructionPlanes.add(pi)
        pl.isLightBulbOn = False
    sk = comp.sketches.add(pl)
    sk.isVisible = False
    return sk


def _spline(sk, pts, z):
    col = adsk.core.ObjectCollection.create()
    for x, y in pts:
        col.add(sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), cm(y), cm(z))))
    sp = sk.sketchCurves.sketchFittedSplines.add(col)
    sp.isClosed = True


def _fillet(comp, edges, r):
    col = adsk.core.ObjectCollection.create()
    for e in edges:
        col.add(e)
    fi = comp.features.filletFeatures.createInput()
    try:
        fi.edgeSetInputs.addConstantRadiusEdgeSet(col, VI(r), True)
    except Exception:
        fi.addConstantRadiusEdgeSet(col, VI(r), True)
    comp.features.filletFeatures.add(fi)


def build_fusion(root):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = 'TriSpray_Silhouette'
    # 1) loft the scaled outlines from z = 0 to just above the highest point of the top
    z_end = H + 2.0
    li = comp.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    for i in range(N_SECTIONS):
        z = z_end * i / (N_SECTIONS - 1)
        sk = _sketch_on(comp, z)
        _spline(sk, section(z), z)
        li.loftSections.add(sk.profiles.item(0))
    li.isSolid = True
    body = comp.features.loftFeatures.add(li).bodies.item(0)
    body.name = 'TriSpray_Silhouette'
    # 2) cut the slanted top: box above the top line, drawn on the XZ plane, cut through all
    sk = comp.sketches.add(comp.xZConstructionPlane)
    sk.isVisible = False
    big = 100.0
    xa, xb = XMIN - big, XMAX + big
    pts = [(xa, top_z(xa)), (xb, top_z(xb)), (xb, H + big), (xa, H + big)]
    P = [sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), 0, cm(z))) for x, z in pts]
    lines = sk.sketchCurves.sketchLines
    prev = None
    first = None
    for i in range(4):
        a = prev.endSketchPoint if prev else P[0]
        ln = lines.addByTwoPoints(a, P[(i + 1) % 4] if i < 3 else first.startSketchPoint)
        first = first or ln
        prev = ln
    ei = comp.features.extrudeFeatures.createInput(sk.profiles.item(0),
                                                   adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setSymmetricExtent(VI(big), True)
    ei.participantBodies = [body]
    comp.features.extrudeFeatures.add(ei)
    # 3) round the top and bottom edges
    top_face = bot_face = None
    for f in body.faces:
        if f.geometry.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType:
            continue
        ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
        if n.z > 0.5:
            top_face = f
        elif n.z < -0.5:
            bot_face = f
    notes = []
    for face, r, name in ((top_face, TOP_R, 'top'), (bot_face, BASE_R, 'bottom')):
        if face is None or r <= 0:
            continue
        try:
            _fillet(comp, [e for e in face.edges], r)
        except Exception:
            notes.append('Fillet on the %s edge (R%.1f) failed; add it by hand.' % (name, r))
    return notes


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        if not isinstance(app.activeProduct, adsk.fusion.Design):
            app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        notes = build_fusion(design.rootComponent)
        s = scale
        msg = ('TriSpray S silhouette built.\n\nW%.0f max (z %.0f), %.1f at the base, %.1f at the top; '
               'R%.0f corners; height %.0f, top slants %.1f mm toward the nozzle corner.'
               % (WIDTH, Z_FULL, WIDTH * s(0), WIDTH * s(H), CORNER_R, H, TOP_DROP))
        if notes:
            msg += '\n\n' + '\n'.join(notes)
        ui.messageBox(msg)
    except Exception:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))


# =====================================================================
# Plain-Python mesh export (same geometry, convex hull of a rounded core)
# =====================================================================
def build_mesh(n_dir=60000):
    """The body is convex, so it is meshed as (core shrunk by r) + ball(r).
    Uses one rounding radius for the mesh: the mean of BASE_R and TOP_R."""
    import numpy as np
    from scipy.spatial import ConvexHull
    r = 0.5 * (BASE_R + TOP_R)
    inner = raw_outline(RV, CROWN, CORNER_R, r, 1.0)
    lift = r * math.sqrt(1.0 + (TOP_DROP / ((XMAX - XMIN) * scale(H))) ** 2)
    pts = []
    for qx, qy in inner:
        lo, hi = r, H
        for _ in range(50):                                # where this column meets the offset top
            mid = 0.5 * (lo + hi)
            if mid < top_z(scale(mid) * qx) - lift:
                lo = mid
            else:
                hi = mid
        for z in np.linspace(r, lo, 60):
            s = scale(z)
            pts.append((s * qx, s * qy, z))
    K = np.array(pts)
    i = np.arange(n_dir) + 0.5
    phi = np.arccos(1 - 2 * i / n_dir)
    th = math.pi * (1 + 5 ** 0.5) * i
    D = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)
    P = K[np.argmax(D @ K.T, axis=1)] + r * D
    P[:, 2] *= H / P[:, 2].max()          # the top rounding takes a little off; snap back to H
    hull = ConvexHull(P)
    used = np.unique(hull.simplices)
    remap = -np.ones(len(P), int)
    remap[used] = np.arange(len(used))
    V, F = P[used], remap[hull.simplices]
    c = V.mean(0)
    for k, (a, b, d) in enumerate(F):
        if np.dot(np.cross(V[b] - V[a], V[d] - V[a]), V[a] - c) < 0:
            F[k] = (a, d, b)
    return V, F


def write_stl(path, V, F):
    import struct
    import numpy as np
    with open(path, 'wb') as f:
        f.write(b'TriSpray S silhouette'.ljust(80, b' '))
        f.write(struct.pack('<I', len(F)))
        for a, b, c in F:
            n = np.cross(V[b] - V[a], V[c] - V[a])
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack('<12fH', *n, *V[a], *V[b], *V[c], 0))


if __name__ == '__main__' and adsk is None:
    import numpy as np
    V, F = build_mesh()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'TriSpraySilhouette.stl')
    write_stl(out, V, F)
    ext = V.max(0) - V.min(0)
    print('size %.2f x %.2f x %.2f mm, %d tris -> %s' % (ext[0], ext[1], ext[2], len(F), out))
    print('width at base %.1f, max %.1f (z %.0f), top %.1f; top slant %.1f mm'
          % (WIDTH * scale(0), WIDTH, Z_FULL, WIDTH * scale(H), TOP_DROP))
