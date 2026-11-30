"""
TriSpray S - looks-like SILHOUETTE only (outer shape, one solid).

Based on the plan shape of TriSprayWorksLikeS.py (soft triangle W56, R22 corners,
crown 1.5, nozzle corner toward +X, 200 mm tall) with two changes:
  * curved sides on a wide base: the plan outline is widest at the bottom and is
    scaled down with height along a smooth curve (full low down, easing in near
    the top), so the sides are not straight lines top to bottom;
  * slightly slanted top: the top face rises TOP_DROP mm toward the nozzle corner;
  * small rounded-rectangle nozzle opening on the +X corner (NOZZLE_* below).
No internals (bottle cavity, top module, button, base ring...).

Two ways to run the same geometry:
  * Fusion 360: Scripts and Add-Ins -> run this file on a NEW, EMPTY design.
  * Plain Python 3 + numpy (+ manifold3d for the nozzle):  python3 TriSpraySilhouette.py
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
WIDTH = 56.0              # width at the base (the widest point)
CORNER_R = 22.0
CROWN = 1.5
OUTLINE_STEP = 1.5        # fit-point spacing of the outline splines

# --- height + silhouette ---
H = 200.0                 # highest point of the slanted top
PROFILE = 'mist'          # 'mist': straight body, S-curve into a waisted neck, flared head
                          # 'taper': wide base curving in to the top (CURVE / BELLY / SCALE_TOP)
# --- 'mist' profile (like a Febreze Air Mist can + trigger head) ---
MIST_SHOULDER = 0.60      # body stays straight up to this fraction of H, then curves in
MIST_NECK_Z = 0.88        # height of the narrowest point (fraction of H)
MIST_NECK = 0.62          # width at the neck, as a share of the base width
MIST_TOP = 0.72           # width of the head at the top, as a share of the base width
# --- 'taper' profile ---
SCALE_TOP = 0.80          # outline scale at the top (z = H): 56 -> 44.8 mm
CURVE = 1.7               # 1 = straight taper; >1 = fuller low down, easing in near the top
BELLY = 0.0               # extra outward bulge at mid-height, as a fraction of the base width (0 = none)
TOP_DROP = 6.0            # top face is this much lower at the back than at the nozzle corner
BASE_R = 3.0              # rounding of the bottom edge
TOP_R = 4.0               # rounding of the top edge
N_SECTIONS = 25           # loft sections in Fusion

# --- nozzle opening on the +X corner (same size/height as TriSprayWorksLikeS) ---
NOZZLE_W = 6.0            # horizontal
NOZZLE_H = 4.0            # vertical
NOZZLE_R = 1.5            # corner radius
NOZZLE_ZC = 176.15        # centre height (= WorksLikeS NOZZLE_ZC for the 200 mm stack)
NOZZLE_DEPTH = 3.0        # recess depth from the corner surface (0 = no opening)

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
def _smooth(t):
    """Smootherstep: 0 -> 1 with zero slope and curvature at both ends."""
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def scale(z):
    """Outline scale at height z (1.0 = base width)."""
    t = min(max(z / H, 0.0), 1.0)
    if PROFILE == 'mist':
        if t <= MIST_SHOULDER:
            return 1.0
        if t <= MIST_NECK_Z:
            return 1.0 + (MIST_NECK - 1.0) * _smooth((t - MIST_SHOULDER) / (MIST_NECK_Z - MIST_SHOULDER))
        return MIST_NECK + (MIST_TOP - MIST_NECK) * _smooth((t - MIST_NECK_Z) / (1.0 - MIST_NECK_Z))
    return 1.0 - (1.0 - SCALE_TOP) * t ** CURVE + BELLY * math.sin(math.pi * t)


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


def _rounded_rect_yz(sk, x, cy, cz, w, h, r):
    """Rounded rectangle centred at (y, z) = (cy, cz) on a sketch lying on the plane X = x."""
    r = min(r, 0.45 * min(w, h))
    arcs = sk.sketchCurves.sketchArcs
    lines = sk.sketchCurves.sketchLines
    hw, hh = w / 2.0 - r, h / 2.0 - r

    def P(y, z):
        return sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), cm(y), cm(z)))
    made = []
    for sy, sz, a0 in ((1, 1, 0.0), (-1, 1, 90.0), (-1, -1, 180.0), (1, -1, 270.0)):
        ccy, ccz = cy + sy * hw, cz + sz * hh

        def pp(a, ccy=ccy, ccz=ccz):
            return P(ccy + r * math.cos(math.radians(a)), ccz + r * math.sin(math.radians(a)))
        made.append((arcs.addByThreePoints(pp(a0), pp(a0 + 45.0), pp(a0 + 90.0)), pp(a0), pp(a0 + 90.0)))

    def near_pt(arc, target):
        s, e = arc.startSketchPoint, arc.endSketchPoint
        return s if s.geometry.distanceTo(target) < e.geometry.distanceTo(target) else e
    for i in range(4):
        a, _, a_end = made[i]
        b, b_start, _ = made[(i + 1) % 4]
        lines.addByTwoPoints(near_pt(a, a_end), near_pt(b, b_start))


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
    # 3) nozzle opening: rounded rectangle on a YZ plane just outside the corner, cut inward
    if NOZZLE_DEPTH > 0:
        x_out = scale(NOZZLE_ZC) * XMAX + 1.0
        pi = comp.constructionPlanes.createInput()
        pi.setByOffset(comp.yZConstructionPlane, VI(x_out))
        pl = comp.constructionPlanes.add(pi)
        pl.isLightBulbOn = False
        sk = comp.sketches.add(pl)
        sk.isVisible = False
        _rounded_rect_yz(sk, x_out, 0.0, NOZZLE_ZC, NOZZLE_W, NOZZLE_H, NOZZLE_R)
        ei = comp.features.extrudeFeatures.createInput(sk.profiles.item(0),
                                                       adsk.fusion.FeatureOperations.CutFeatureOperation)
        ei.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI(1.0 + NOZZLE_DEPTH)),
                            adsk.fusion.ExtentDirections.NegativeExtentDirection)
        ei.participantBodies = [body]
        comp.features.extrudeFeatures.add(ei)
    # 4) round the top and bottom edges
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
        msg = ('TriSpray S silhouette built (%s profile).\n\nW%.0f at the base, %.1f at the top; '
               'R%.0f corners; height %.0f, top slants %.1f mm toward the nozzle corner.'
               % (PROFILE, WIDTH, WIDTH * s(H), CORNER_R, H, TOP_DROP))
        if notes:
            msg += '\n\n' + '\n'.join(notes)
        ui.messageBox(msg)
    except Exception:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))


# =====================================================================
# Plain-Python mesh export (same geometry, lofted rings)
# =====================================================================
def build_mesh(fillet_steps=10, mid_rows=160):
    """Lofted rings: each outline point is a column, scaled by scale(z), rounded at the
    bottom (BASE_R) and at its own top under the slanted face (TOP_R). Works for any
    profile, including waisted ones."""
    import numpy as np
    pts = np.array(raw_outline(RV, CROWN, CORNER_R, 0.0, 1.0))
    n = len(pts)
    tang = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    nrm = np.stack([tang[:, 1], -tang[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    tops = []
    for x, _ in pts:                                   # column top under the slanted face
        z = H
        for _ in range(12):
            z = top_z(scale(z) * x)
        tops.append(z)
    rows = [('b', a) for a in np.linspace(0, math.pi / 2, fillet_steps + 1)]
    rows += [('m', t) for t in np.linspace(0, 1, mid_rows + 2)[1:-1]]
    rows += [('t', a) for a in np.linspace(math.pi / 2, 0, fillet_steps + 1)]
    V = []
    for kind, v in rows:
        for i in range(n):
            zt = tops[i]
            if kind == 'b':
                z, d = BASE_R * (1 - math.cos(v)), BASE_R * (1 - math.sin(v))
            elif kind == 't':
                z, d = zt - TOP_R * (1 - math.cos(v)), TOP_R * (1 - math.sin(v))
            else:
                z, d = BASE_R + (zt - TOP_R - BASE_R) * v, 0.0
            s = scale(z)
            V.append((s * pts[i, 0] - d * nrm[i, 0], s * pts[i, 1] - d * nrm[i, 1], z))
    R = len(rows)
    F = []
    for k in range(R - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            c, d = (k + 1) * n + (i + 1) % n, (k + 1) * n + i
            F += [(a, b, c), (a, c, d)]
    cb = len(V); V.append((0.0, 0.0, 0.0))
    F += [(cb, (i + 1) % n, i) for i in range(n)]
    ct = len(V); V.append((0.0, 0.0, top_z(0.0)))
    L = (R - 1) * n
    F += [(ct, L + i, L + (i + 1) % n) for i in range(n)]
    V, F = np.array(V, float), np.array(F)
    if NOZZLE_DEPTH > 0:
        V, F = _cut_nozzle(V, F)
    return V, F


def _cut_nozzle(V, F):
    """Boolean-subtract the nozzle recess (needs manifold3d)."""
    import numpy as np
    import manifold3d as m3
    body = m3.Manifold(m3.Mesh(vert_properties=np.asarray(V, np.float32),
                               tri_verts=np.asarray(F, np.uint32)))
    r = min(NOZZLE_R, 0.45 * min(NOZZLE_W, NOZZLE_H))
    rect = m3.CrossSection.square((NOZZLE_W - 2 * r, NOZZLE_H - 2 * r), center=True).offset(
        r, m3.JoinType.Round, circular_segments=32)
    x_out = scale(NOZZLE_ZC) * XMAX + 1.0
    length = 1.0 + NOZZLE_DEPTH
    # extrude along +Z, then turn it so the extrusion runs along -X from x_out
    tool = rect.extrude(length)                       # profile in (u, v) = (y, z), along +w
    tool = tool.transform([[0, 0, -1, x_out],          # x = x_out - w
                           [1, 0, 0, 0.0],             # y = u
                           [0, 1, 0, NOZZLE_ZC]])      # z = v + zc
    out = (body - tool).to_mesh()
    return np.asarray(out.vert_properties)[:, :3].astype(float), np.asarray(out.tri_verts)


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
    zs = [z * 0.5 for z in range(int(2 * H) + 1)]
    zn = min(zs, key=scale)
    print('profile %s: base %.1f, narrowest %.1f at z %.0f, top %.1f; top slant %.1f mm'
          % (PROFILE, WIDTH, WIDTH * scale(zn), zn, WIDTH * scale(H), TOP_DROP))
