"""
TriSpray S (small) works-like prototype -- CURVED version.  Fusion script (Python).

Same parts and mechanism as TriSprayWorksLikeS.py. What changes is the outside:
  * the plan outline is scaled with height (scale(z)): straight up to SHOULDER_Z, an S-curve in
    to a waist (NECK_S at NECK_Z), then a slight flare to the button head (HEAD_S from HEAD_Z up);
    every inner feature (wall, lip, locator plate, tray, button cap, nozzle) follows that outline;
  * the top is slanted: the rim rises TOP_DROP mm toward the nozzle corner; the highest point is
    H_MAX, the button sits at the low (back) side of the rim, so the whole internal stack sits
    TOP_DROP lower than in the straight version.
The waist is limited by what is inside (collar + locator plate, plunger sleeve, spray path):
report() lists the clearance; keep NECK_S >= about 0.77.

Runs two ways:
  * Fusion 360: run on a NEW, EMPTY design (builds the parametric parts, as before).
  * Plain Python 3 + numpy + manifold3d:  python3 TriSprayWorksLikeS_Curved.py
    -> writes one STL per printed part into ./print/ (assembly coordinates) and prints report().
    The STLs skip the small cosmetic fillets (rim, tray floor, cap top).

--- original notes ---
TriSpray S (small) works-like prototype.  Fusion script (Python).
小号三角喷雾 works-like 原型：新的小瓶子 + W56 R22 外形（looks-like 样件 A）。

Same part list and working principle as TriSprayWorksLike.py:
  Body, Top_Module, Plunger, Button_Cap, Base_Ring, Base_Hub, Shims
plus REF_Bottle (fit-check dummy of the real bottle, not printed).

What changed against the big version
  * Plan shape is the soft triangle of looks-like sample A_W56_R22 (crowned long faces,
    R22 corners, no flats) instead of the truncated triangle.
  * No spray horn. The measured spray is wide (115 x 90 at 100 mm, about 60 x 48 deg) and the
    orifice sits ~15 mm inside the corner. Looks come first, so the corner only gets a small
    rounded-rectangle nozzle opening (NOZZLE_W x NOZZLE_H): the core of the spray leaves through
    it, the rest lands on the inside of the wall, runs down through a drain hole in the locator
    plate and collects on the Body floor (empty it now and then).
  * Same height as looks-like A (rim at RIM_TARGET = 200): the bottle stands on a raised floor.
  * Base detent is magnetic: three D12 x 2.8 disc magnets in the ring's top face (one per corner)
    and one (BODY_MAGNETS) in the Body floor above them. Each 120 deg step a pair lines up and
    snaps. The hub is now just a solid spigot + flange the ring turns on.
    Polarity: before gluing, let a ring magnet and a body magnet snap together, mark both OUTER
    faces, and push each magnet into its pocket marked face first.

Axes: Z up, z = 0 is the bottom of the base. O (x = y = 0) is the centre of the triangle and
the axis the base ring turns about. The nozzle corner points to +X. The bottle axis sits at
x = BOTTLE_OFFSET, y = 0. Run on a NEW, EMPTY design.

Loading: pull the Top_Module straight up, drop the bottle into the Body with the actuator
orifice facing +X, push the Top_Module back on.
"""
import math
import os
import traceback

try:
    import adsk.core
    import adsk.fusion
except ImportError:          # plain Python: STL export only
    adsk = None

# =====================================================================
# PARAMETERS  (mm, degrees)
# =====================================================================
# --- bottle (measured, new small bottle) ---
ACT_D = 15.6              # A actuator diameter
ACT_H = 24.5              # B actuator height
COLLAR_D = 27.2           # C pump collar diameter
COLLAR_H = 18.4           # D pump collar height
BODY_H = 96.5             # E bottle body height
BOTTLE_TOTAL_H = 137.7    # F overall height, actuator at rest
BOTTLE_OD = 39.7          # G bottle body diameter
PUMP_STROKE = 5.5         # J press-down travel
ORIFICE_BELOW_TOP = 4.7   # N orifice centre below the actuator top
INSERT_D = 5.2            # nozzle insert face on the actuator side

# --- spray (measured: 115 wide x 90 high at 100 mm) ---
SPRAY_HALF_W = 29.9       # horizontal half angle = atan(57.5 / 100)
SPRAY_HALF_H = 24.2       # vertical half angle   = atan(45 / 100)
SPRAY_ANGLE_MARGIN = 2.0  # added to both half angles
SPRAY_EDGE_MARGIN = 0.5   # added all round
SPRAY_TRAVEL = 5.5        # part of the stroke during which it sprays (sizes the cut through the sleeve)

# --- visible nozzle opening on the corner (looks first: small, the rest of the mist stays inside) ---
NOZZLE_W = 6.0            # looks-like sample used 3.5 x 3.5
NOZZLE_H = 4.0
NOZZLE_R = 1.5
NOZZLE_STROKE_POS = 0.5   # opening centre on the orifice line at this fraction of the stroke (0 = at rest, 1 = pressed)
DRAIN_D = 3.0             # hole in the locator plate under the nozzle so caught mist runs down (0 = none)

# --- outline (looks-like sample A) ---
WIDTH = 56.0
CORNER_R = 22.0
CROWN = 1.5
WALL = 2.0
BOTTLE_OFFSET = 6.0       # bottle axis moved from O toward the nozzle corner (+X); 6.6 = touching
BOTTLE_CLR = 0.3          # radial clearance bottle -> walls / ribs / floor ring
OUTLINE_STEP = 1.5        # fit-point spacing of the outline splines

# --- curved silhouette (new) ---
H_MAX = 200.0             # highest point of the slanted top (at the nozzle corner)
TOP_DROP = 6.0            # rim is this much lower at the back; the button sits at the low side
SLANT_DEG = 10.0          # if set, overrides TOP_DROP: slant of the rim in degrees across the head
SLANT_CAP = True          # True: button top cut parallel to the rim (slanted), rounded by CAP_TOP_R
OUT_DIR = 'print_slant10'           # STL folder / name tag for the plain-Python export (None = by PROFILE)
OUT_TAG = 'Slant10'
ROUND_TOP = True          # True: the STL export also rounds the rim (RIM_OUTER_R / TRAY_LIP_R) and cap top
PROFILE = 'waist'         # 'waist': straight body, S-curve into a waist, flared head
                          # 'taper': no waist -- wider base curving smoothly in to the head
TAPER_BASE_W = 68.0       # 'taper': width at the very bottom (mm)
TAPER_P = 2.5             # 'taper': curve shape; 1 = straight cone, higher = fuller low down
SHOULDER_Z = 140.0        # straight body below this (keeps the bottle fit and the base ring as before)
NECK_Z = 168.0            # narrowest point of the waist
NECK_S = 0.78             # outline scale at the waist (1.0 = WIDTH)
HEAD_Z = 179.0            # head reaches HEAD_S here and stays straight above (tray + button)
HEAD_S = 0.96             # outline scale of the head (>= ~0.95 so the button cap still wraps the stem)

# --- vertical stack ---
RING_H_ZONE = 18.0        # base zone height; Body starts here
FLOOR_T = 3.6             # Body floor (holds a 2.8 mm magnet from below with 0.7 mm left on top)
SHIM_NOM = 1.0            # nominal shim under the bottle (print 0.5 / 1.0 / 1.5)
RIM_TARGET = H_MAX - TOP_DROP  # base bottom to the LOW side of the rim, same as looks-like A_W56_R22 (0 = no riser, as short as the bottle allows)
                          # the difference is made up by a raised floor under the bottle (solid, prints with infill)
SEAM_ABOVE_BODY = 10.0    # Body / Top_Module split above the bottle body top (lip must stay above the shoulder)
LOC_ABOVE_COLLAR = 12.6   # collar locator plate above the collar bottom

# --- body locating features ---
REAR_RIB_W = 2.0
VRIB_W = 3.0              # ribs on the two long faces either side of the nozzle corner (if there is a gap)
RIB_Z0_ABOVE_FLOOR = 2.0
RIB_TOP_BELOW_BODY = 12.0 # VERIFY: ribs stop this far below the bottle body top (clear of the shoulder)
FLOOR_RING_W = 1.5
FLOOR_RING_H = 2.0

# --- top module ---
LIP_H = 8.0
LIP_T = 1.5
LIP_CLR = 0.15            # per side
TRAY_RIM_INSET = 4.0      # tray opening, inset from the outer surface (as looks-like)
TRAY_FLOOR_INSET = 6.0    # tray floor outline, inset from the outer surface
TRAY_FLOOR_T = 2.5
TRAY_FLOOR_R = 3.0
TRAY_LIP_R = 1.0
RIM_OUTER_R = 3.0
LOC_T = 2.5               # collar locator plate
LOC_CLR = 0.2             # per side around the collar
SLEEVE_ID = 21.0          # plunger guide sleeve
SLEEVE_WALL = 2.0

# --- plunger + button cap ---
SOCKET_FIT = 0.1          # socket bore = ACT_D + this
SOCKET_DEPTH = 10.0
SOCKET_OD = 20.5
FLANGE_R = 11.5           # bottom flange; hits the sleeve bottom = upward stop
FLANGE_T = 1.0
FLANGE_GAP = 0.5
TOPPLATE_T = 1.5
TOPPLATE_GAP = 1.0
STEM_IN = 5.0             # triangular stem inradius (anti-rotation)
STEM_CLR = 0.35
DISH_D = 16.0             # finger dish in the button top, centred over the plunger axis (0 = none)
DISH_DEPTH = 2.0
STEM_CHAMFER = 0.5        # chamfers on the stem tip, both ends of the stem hole and the cap pocket mouth
STEM_ROT = 0.0            # stem triangle rotation (deg) about the bottle axis

WIN_W = 9.0               # orifice window in the socket
WIN_H = 7.0
BUTTON_GAP = 1.0          # cap outline clears the tray floor fillet by this much (as looks-like)
BUTTON_CORNER_R = 8.0
CAP_T = 6.0
CAP_TOP_R = 2.0
CAP_PROUD = 1.0
CAP_STROKE_MARGIN = 0.4
CAP_POCKET_DEPTH = 4.0
CAP_POCKET_CLR = 0.1

# --- base ring + hub (120 deg detents) ---
RING_AX_CLR = 0.3
SPIGOT_D = 20.0           # solid hub spigot the ring turns on
RING_BORE_CLR = 0.3       # per side
HUB_FLANGE_D = 34.0       # flange under the ring keeps it on
HUB_FLANGE_T = 3.0
RING_CB_CLR = 0.3         # per side around the flange
PIN_D = 3.0               # 2 pins hub -> Body floor (stop the hub turning; glue them too)
PIN_H = 1.8
PIN_HOLE_CLR = 0.3
PIN_R = 6.0
PIN_ANGLES = (0.0, 180.0)
# magnetic detent: Ø12 x 2.8 disc magnets, ring magnets at the 3 corners, body magnet(s) above them.
# At every 120 deg step a ring magnet lines up under a body magnet and the pair snaps together.
MAG_D = 12.0
MAG_H = 2.8
MAG_CLR = 0.1             # per side in the pocket (press + a drop of glue)
MAG_RECESS = 0.1          # magnet face sits this far inside the pocket mouth; raise it to soften the click
MAG_R = 20.0              # pocket centre radius from O, on the corner directions
BODY_MAGNETS = 1          # 1 = one snapping pair per step (lighter); 3 = all three corners (much stronger)
MARK_SIZE = 2.0
MARK_DEPTH = 0.6
MARK_PITCH = 3.0

# --- shims ---
SHIM_D = 38.0
SHIM_TS = (0.5, 1.0, 1.5)
SHIM_X0 = 90.0

SHOW_REFERENCE = True

# =====================================================================
# plan geometry (pure Python, mm) -- same soft triangle as the looks-like script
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


def soft(d, corner_r=CORNER_R, step=OUTLINE_STEP):
    return raw_outline(RV, CROWN, corner_r, d, step)


def _smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6.0 * t - 15.0) + 10.0)


def scale(z):
    """Outline scale at height z (1.0 = WIDTH).
    'waist': 1 -> NECK_S (S-curve) -> HEAD_S (flare) -> straight.
    'taper': TAPER_BASE_W at z = 0 easing in to HEAD_S at HEAD_Z, straight above."""
    if PROFILE == 'taper':
        if z >= HEAD_Z:
            return HEAD_S
        b = TAPER_BASE_W / WIDTH
        return HEAD_S + (b - HEAD_S) * (1.0 - (max(z, 0.0) / HEAD_Z) ** TAPER_P)
    if z <= SHOULDER_Z:
        return 1.0
    if z <= NECK_Z:
        return 1.0 + (NECK_S - 1.0) * _smooth((z - SHOULDER_Z) / (NECK_Z - SHOULDER_Z))
    if z <= HEAD_Z:
        return NECK_S + (HEAD_S - NECK_S) * _smooth((z - NECK_Z) / (HEAD_Z - NECK_Z))
    return HEAD_S


def soft_z(d, z, corner_r=CORNER_R, step=OUTLINE_STEP):
    """Outline at height z (scaled by scale(z)) offset inward by d (mm, true offset)."""
    s = scale(z)
    return [(s * x, s * y) for x, y in raw_outline(RV, CROWN, corner_r, d / s, step / s)]


def dist_to_outline(x, y, pts):
    best = 1e9
    seq = pts + [pts[0]]
    for a, b in zip(seq[:-1], seq[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / L2))
        best = min(best, math.hypot(x - a[0] - t * dx, y - a[1] - t * dy))
    return best


def ray_hit(x0, y0, ang_deg, pts):
    """Distance from (x0, y0) along the direction ang_deg to the closed outline."""
    dx, dy = math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))
    best = None
    seq = pts + [pts[0]]
    for a, b in zip(seq[:-1], seq[1:]):
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        t = ((a[0] - x0) * ey - (a[1] - y0) * ex) / den
        v = ((a[0] - x0) * dy - (a[1] - y0) * dx) / den
        if t > 0 and -1e-9 <= v <= 1 + 1e-9 and (best is None or t < best):
            best = t
    return best


def surface_x(y, pts):
    """x of the nozzle-corner surface at height y (plan view)."""
    t = ray_hit(0.0, y, 0.0, pts)
    return t if t is not None else 0.0


# =====================================================================
# derived
# =====================================================================
OUT_FINE = soft(0.0, step=0.3)
IN_FINE = soft(WALL, step=0.3)
XMAX = max(p[0] for p in OUT_FINE)                      # nozzle corner apex
DEPTH = XMAX - min(p[0] for p in OUT_FINE)
XMIN = min(p[0] for p in OUT_FINE)
XH0, XH1 = XMIN * HEAD_S, XMAX * HEAD_S                  # head outline, back / front
if SLANT_DEG:
    TOP_DROP = math.tan(math.radians(SLANT_DEG)) * (XH1 - XH0)
_BD = TRAY_FLOOR_INSET + TRAY_FLOOR_R + BUTTON_GAP                        # = BTN_D (below)
X_CB = (min(p[0] for p in soft_z(_BD, HEAD_Z + 1.0, max(_BD + BUTTON_CORNER_R, CORNER_R)))
        if SLANT_CAP else XH0)                                             # back edge of the button
# the stack is sized so the rim plane, measured over the back edge of the button, is the target
RIM_TARGET = H_MAX - TOP_DROP * (XH1 - X_CB) / (XH1 - XH0)
E = BOTTLE_OFFSET
RB = BOTTLE_OD / 2.0 + BOTTLE_CLR
_RIM_NO_RISER = (RING_H_ZONE + FLOOR_T + SHIM_NOM + BOTTLE_TOTAL_H + TOPPLATE_T + TOPPLATE_GAP
                 + TRAY_FLOOR_T + PUMP_STROKE + CAP_STROKE_MARGIN + CAP_T - CAP_PROUD)
RISER = max(0.0, RIM_TARGET - _RIM_NO_RISER) if RIM_TARGET > 0 else 0.0
FLOOR_TOP_Z = RING_H_ZONE + FLOOR_T + RISER
BOTTLE_Z0 = FLOOR_TOP_Z + SHIM_NOM
BODY_TOP_Z = BOTTLE_Z0 + BODY_H
ACT_TOP_Z = BOTTLE_Z0 + BOTTLE_TOTAL_H
ACT_Z0 = ACT_TOP_Z - ACT_H
COLLAR_Z1 = ACT_Z0
COLLAR_Z0 = COLLAR_Z1 - COLLAR_H
SEAM_Z = BODY_TOP_Z + SEAM_ABOVE_BODY
LOC_Z0 = COLLAR_Z0 + LOC_ABOVE_COLLAR
ORIFICE_Z = ACT_TOP_Z - ORIFICE_BELOW_TOP
ORIFICE_X = E + ACT_D / 2.0
SOCKET_BOT = ACT_TOP_Z - SOCKET_DEPTH
SLEEVE_BOT = SOCKET_BOT + FLANGE_T + FLANGE_GAP
TRAY_FLOOR_BOT = ACT_TOP_Z + TOPPLATE_T + TOPPLATE_GAP
TRAY_FLOOR_TOP = TRAY_FLOOR_BOT + TRAY_FLOOR_T
CAP_BOT = TRAY_FLOOR_TOP + PUMP_STROKE + CAP_STROKE_MARGIN
CAP_TOP = CAP_BOT + CAP_T
RIM_Z = CAP_TOP - CAP_PROUD                              # rim plane over the back edge of the button
RIM_LO = RIM_Z - TOP_DROP * (X_CB - XH0) / (XH1 - XH0)   # LOW (back) side of the rim
RIM_HI = RIM_LO + TOP_DROP                               # = H_MAX at the nozzle corner


def top_plane_z(x):
    """Rim plane: RIM_HI at the front of the head outline, RIM_LO at its back."""
    return RIM_LO + (RIM_HI - RIM_LO) * (x - XH0) / (XH1 - XH0)


def dish_sphere():
    """(centre x, centre z, radius) of the sphere that cuts the finger dish: a DISH_D wide,
    DISH_DEPTH deep scoop in the button top, centred on the plunger axis and square to the slope."""
    R = (DISH_D ** 2 / 4.0 + DISH_DEPTH ** 2) / (2.0 * DISH_DEPTH)
    a = math.atan((RIM_HI - RIM_LO) / (XH1 - XH0))
    nx, nz = -math.sin(a), math.cos(a)                    # outward normal of the slanted top
    z0 = cap_plane_z(E)
    return E + nx * (R - DISH_DEPTH), z0 + nz * (R - DISH_DEPTH), R


def cap_plane_z(x):
    """Top of the button at rest: flat at CAP_TOP, or parallel to the rim (CAP_PROUD above it)."""
    return top_plane_z(x) + CAP_PROUD if SLANT_CAP else CAP_TOP
RIB_Z1 = BODY_TOP_Z - RIB_TOP_BELOW_BODY
RING_H = RING_H_ZONE - RING_AX_CLR
RING_CB_DEPTH = HUB_FLANGE_T + RING_AX_CLR
RING_BORE = SPIGOT_D + 2.0 * RING_BORE_CLR
RING_CB_D = HUB_FLANGE_D + 2.0 * RING_CB_CLR
MAG_POCKET_D = MAG_D + 2.0 * MAG_CLR
MAG_POCKET_H = MAG_H + MAG_RECESS
MAG_ANGLES = (0.0, 120.0, 240.0)
BTN_D = TRAY_FLOOR_INSET + TRAY_FLOOR_R + BUTTON_GAP    # cap outline inset
BTN_R = max(BTN_D + BUTTON_CORNER_R, CORNER_R)          # rounding used for tray and cap
TAN_W = math.tan(math.radians(SPRAY_HALF_W + SPRAY_ANGLE_MARGIN))
TAN_H = math.tan(math.radians(SPRAY_HALF_H + SPRAY_ANGLE_MARGIN))
LIP_OUT_D = WALL + LIP_CLR
LIP_IN_D = WALL + LIP_CLR + LIP_T


def spray_box(x):
    """Spray clearance at plane x: (y half width, z low, z high), over SPRAY_TRAVEL of the stroke."""
    d = max(0.0, x - ORIFICE_X)
    hw = SPRAY_EDGE_MARGIN + d * TAN_W
    zlo = ORIFICE_Z - SPRAY_TRAVEL - SPRAY_EDGE_MARGIN - d * TAN_H
    zhi = ORIFICE_Z + SPRAY_EDGE_MARGIN + d * TAN_H
    return hw, zlo, zhi


NOZZLE_ZC = ORIFICE_Z - PUMP_STROKE * NOZZLE_STROKE_POS
# the opening is a straight cut along X, from just inside the inner wall to outside the corner
IN_NOZ = soft_z(WALL, NOZZLE_ZC, step=0.3)
NOZZLE_X_IN = min(p[0] for p in IN_NOZ if p[0] > 0.0 and abs(p[1]) <= NOZZLE_W / 2.0 + 1.0) - 0.5
NOZZLE_X_OUT = XMAX * scale(NOZZLE_ZC)                   # corner surface at the nozzle
CONE_X0 = E + SLEEVE_ID / 2.0 - 0.5
CONE_X1 = NOZZLE_X_IN     # internal spray clearance stops short of the wall (wall stays intact around the opening)


def nozzle_share():
    """Rough share of the spray that leaves through the opening when the orifice is level with it."""
    d = NOZZLE_X_OUT - ORIFICE_X
    fw = min(1.0, math.degrees(math.atan(NOZZLE_W / 2.0 / d)) / SPRAY_HALF_W)
    fh = min(1.0, math.degrees(math.atan(NOZZLE_H / 2.0 / d)) / SPRAY_HALF_H)
    return fw * fh


def tri_pts(cx, cy, inr):
    return [(cx + 2.0 * inr * math.cos(math.radians(a + STEM_ROT)), cy + 2.0 * inr * math.sin(math.radians(a + STEM_ROT)))
            for a in (0.0, 120.0, 240.0)]


def cap_wall():
    """Thinnest button-cap wall around the stem pocket (mm)."""
    cap = soft_z(BTN_D, CAP_BOT, BTN_R, step=0.3)
    pocket = tri_pts(E, 0.0, STEM_IN + CAP_POCKET_CLR)
    worst = 1e9
    for i in range(3):
        a, b = pocket[i], pocket[(i + 1) % 3]
        for k in range(21):
            x, y = a[0] + (b[0] - a[0]) * k / 20.0, a[1] + (b[1] - a[1]) * k / 20.0
            inside = ray_hit(0.0, 0.0, math.degrees(math.atan2(y, x)), cap) > math.hypot(x, y)
            d = dist_to_outline(x, y, cap)
            worst = min(worst, d if inside else -d)
    return worst


# =====================================================================
# Fusion helpers  (internal unit is cm)
# =====================================================================
if adsk is not None:
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
else:
    NEW, JOIN, CUT = 'new', 'join', 'cut'
WARN = []


def cm(v):
    return v / 10.0


def VI(v_mm):
    return adsk.core.ValueInput.createByReal(cm(v_mm))


def new_comp(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ.component


def plane_off(comp, base, off):
    if abs(off) < 1e-9:
        return base
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(base, VI(off))
    pl = comp.constructionPlanes.add(pi)
    pl.isLightBulbOn = False
    return pl


class Sk(object):
    """Sketch wrapper that takes model-space mm coordinates (XY sketch: x, y; YZ sketch: y, z)."""

    def __init__(self, comp, pl, z=None, x=None):
        self.sk = comp.sketches.add(pl)
        self.sk.isVisible = False
        self.z, self.x = z, x

    def P(self, a, b):
        if self.z is not None:
            p = adsk.core.Point3D.create(cm(a), cm(b), cm(self.z))
        else:
            p = adsk.core.Point3D.create(cm(self.x), cm(a), cm(b))
        return self.sk.modelToSketchSpace(p)

    def spline(self, pts):
        col = adsk.core.ObjectCollection.create()
        for p in pts:
            col.add(self.P(*p))
        sp = self.sk.sketchCurves.sketchFittedSplines.add(col)
        sp.isClosed = True

    def poly(self, pts):
        lines = self.sk.sketchCurves.sketchLines
        first = prev = None
        for i in range(1, len(pts)):
            a = prev.endSketchPoint if prev else self.P(*pts[0])
            ln = lines.addByTwoPoints(a, self.P(*pts[i]))
            first = first or ln
            prev = ln
        lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)

    def rect(self, a0, b0, a1, b1):
        self.poly([(a0, b0), (a1, b0), (a1, b1), (a0, b1)])

    def rounded_rect(self, ca, cb, w, h, r):
        r = min(r, 0.45 * min(w, h))
        arcs = self.sk.sketchCurves.sketchArcs
        lines = self.sk.sketchCurves.sketchLines
        hw, hh = w / 2.0 - r, h / 2.0 - r
        made = []
        for (sx, sy, a0) in ((1, 1, 0.0), (-1, 1, 90.0), (-1, -1, 180.0), (1, -1, 270.0)):
            cx, cy = ca + sx * hw, cb + sy * hh

            def pp(a):
                return self.P(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
            made.append((arcs.addByThreePoints(pp(a0), pp(a0 + 45.0), pp(a0 + 90.0)), pp(a0), pp(a0 + 90.0)))

        def near_pt(arc, target):
            s, e = arc.startSketchPoint, arc.endSketchPoint
            return s if s.geometry.distanceTo(target) < e.geometry.distanceTo(target) else e
        for i in range(4):
            a, _, a_end = made[i]
            b, b_start, _ = made[(i + 1) % 4]
            lines.addByTwoPoints(near_pt(a, a_end), near_pt(b, b_start))

    def circle(self, cx, cy, r):
        self.sk.sketchCurves.sketchCircles.addByCenterRadius(self.P(cx, cy), cm(r))

    def sector(self, cx, cy, r0, r1, a0, a1):
        arcs = self.sk.sketchCurves.sketchArcs
        lines = self.sk.sketchCurves.sketchLines

        def pp(r, a):
            return self.P(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
        am = 0.5 * (a0 + a1)
        outer = arcs.addByThreePoints(pp(r1, a0), pp(r1, am), pp(r1, a1))
        inner = arcs.addByThreePoints(pp(r0, a0), pp(r0, am), pp(r0, a1))

        def near_pt(arc, target):
            s, e = arc.startSketchPoint, arc.endSketchPoint
            return s if s.geometry.distanceTo(target) < e.geometry.distanceTo(target) else e
        for a in (a0, a1):
            lines.addByTwoPoints(near_pt(outer, pp(r1, a)), near_pt(inner, pp(r0, a)))

    def profiles(self):
        return [self.sk.profiles.item(i) for i in range(self.sk.profiles.count)]

    def prof(self, pick='only'):
        ps = self.profiles()
        if not ps:
            raise RuntimeError('sketch has no closed profile')
        if pick == 'only' or len(ps) == 1:
            return ps[0]
        ps.sort(key=lambda p: p.areaProperties().area)
        return ps[0] if pick == 'min' else ps[-1]

    def all_profiles(self):
        col = adsk.core.ObjectCollection.create()
        for p in self.profiles():
            col.add(p)
        return col


def extrude(comp, prof, h, op, body=None, negative=False):
    ei = comp.features.extrudeFeatures.createInput(prof, op)
    dirn = (adsk.fusion.ExtentDirections.NegativeExtentDirection if negative
            else adsk.fusion.ExtentDirections.PositiveExtentDirection)
    ei.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI(h)), dirn)
    if body is not None and op != NEW:
        ei.participantBodies = [body]
    return comp.features.extrudeFeatures.add(ei)


def xy(comp, z):
    return Sk(comp, plane_off(comp, comp.xYConstructionPlane, z), z=z)


def yz(comp, x):
    return Sk(comp, plane_off(comp, comp.yZConstructionPlane, x), x=x)


def prism(comp, pts, z0, h, op, body=None):
    s = xy(comp, z0)
    s.poly(pts)
    return extrude(comp, s.prof(), h, op, body)


def soft_prism(comp, d, z0, h, op, body=None, corner_r=CORNER_R):
    s = xy(comp, z0)
    s.spline(soft(d, corner_r))
    return extrude(comp, s.prof(), h, op, body)


def soft_ring(comp, d0, d1, z0, h, op, body=None):
    """Band between the outline offsets d0 (outer) and d1 (inner)."""
    s = xy(comp, z0)
    s.spline(soft(d0))
    s.spline(soft(d1))
    return extrude(comp, s.prof('min'), h, op, body)


def loft_z(lo, hi, step=3.0, extra=()):
    """Section heights for a loft between lo and hi (always includes lo, hi and the profile knots)."""
    n = max(1, int(math.ceil((hi - lo) / step)))
    zs = set(lo + (hi - lo) * i / n for i in range(n + 1))
    zs.update(z for z in (SHOULDER_Z, NECK_Z, HEAD_Z) + tuple(extra) if lo < z < hi)
    return sorted(zs)


def shell(comp, d, z0, z1, op, body=None):
    """Solid between z0 and z1 whose outline is soft_z(d, z): a prism up to SHOULDER_Z (straight
    part), a loft through the curved part, and a prism again above HEAD_Z."""
    feats = []

    def add(feat):
        feats.append(feat)
        return feat.bodies.item(0) if feat.bodies.count else None
    pieces = []
    straight_to = SHOULDER_Z if PROFILE == 'waist' else -1.0
    a, b = z0, min(z1, straight_to)
    if b > a + 1e-6:
        pieces.append(('prism', a, b))
    a, b = max(z0, straight_to), min(z1, HEAD_Z)
    if b > a + 1e-6:
        pieces.append(('loft', a, b))
    a, b = max(z0, HEAD_Z), z1
    if b > a + 1e-6:
        pieces.append(('prism', a, b))
    for kind, a, b in pieces:
        this_op = op
        if op == NEW and body is not None:
            this_op = JOIN
        if kind == 'prism':
            s = xy(comp, a)
            s.spline(soft_z(d, a + 1e-3))
            f = extrude(comp, s.prof(), b - a + (0.01 if this_op == JOIN else 0.0), this_op, body)
        else:
            li = comp.features.loftFeatures.createInput(this_op)
            for z in loft_z(a, b):
                s = xy(comp, z)
                s.spline(soft_z(d, z))
                li.loftSections.add(s.prof())
            li.isSolid = True
            if body is not None and this_op != NEW:
                try:
                    li.participantBodies = [body]
                except Exception:
                    pass
            f = comp.features.loftFeatures.add(li)
        nb = add(f)
        if op == NEW and body is None:
            body = nb
    return body


def clip_join(comp, target, piece, z0, z1):
    """Trim `piece` to the outer surface between z0 and z1 (so it can never poke through a
    leaning wall), then join it to `target`."""
    tool = shell(comp, 0.0, z0, z1, NEW)
    cf = comp.features.combineFeatures
    tools = adsk.core.ObjectCollection.create()
    tools.add(tool)
    ci = cf.createInput(piece, tools)
    ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation
    ci.isKeepToolBodies = False
    cf.add(ci)
    tools = adsk.core.ObjectCollection.create()
    tools.add(piece)
    ci = cf.createInput(target, tools)
    ci.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
    cf.add(ci)


def ring_z(comp, d0, d1, z0, h, op, body=None):
    """Band between the scaled outline offsets d0 (outer, taken at the top so it never pokes
    through a narrowing wall) and d1 (inner, taken at z0)."""
    s = xy(comp, z0)
    s.spline(soft_z(d0, z0 + h))
    s.spline(soft_z(d1, z0))
    return extrude(comp, s.prof('min'), h, op, body)


def cylinder(comp, cx, cy, r, z0, h, op, body=None):
    s = xy(comp, z0)
    s.circle(cx, cy, r)
    return extrude(comp, s.prof(), h, op, body)


def annulus(comp, cx, cy, r0, r1, z0, h, op, body=None):
    s = xy(comp, z0)
    s.circle(cx, cy, r0)
    s.circle(cx, cy, r1)
    return extrude(comp, s.prof('min'), h, op, body)


def sector_cut(comp, r0, r1, a0, a1, z0, h, body):
    s = xy(comp, z0)
    s.sector(0.0, 0.0, r0, r1, a0, a1)
    return extrude(comp, s.prof(), h, CUT, body)


def loft(comp, p1, p2, op, body=None):
    li = comp.features.loftFeatures.createInput(op)
    li.loftSections.add(p1)
    li.loftSections.add(p2)
    li.isSolid = True
    if body is not None and op != NEW:
        try:
            li.participantBodies = [body]
        except Exception:
            pass
    return comp.features.loftFeatures.add(li)


def fillet(comp, edges, r, label):
    if r <= 0:
        return
    if not edges:
        WARN.append('Fillet "%s": no edges found, skipped.' % label)
        return
    col = adsk.core.ObjectCollection.create()
    for e in edges:
        col.add(e)
    try:
        fi = comp.features.filletFeatures.createInput()
        try:
            fi.edgeSetInputs.addConstantRadiusEdgeSet(col, VI(r), True)
        except Exception:
            fi.addConstantRadiusEdgeSet(col, VI(r), True)
        comp.features.filletFeatures.add(fi)
    except Exception:
        WARN.append('Fillet "%s" (R%.1f) failed; add it by hand or lower the radius.' % (label, r))


def edges_where(body, test):
    out = []
    for e in body.edges:
        bb = e.boundingBox
        p = e.pointOnEdge
        if test(bb.minPoint.z * 10.0, bb.maxPoint.z * 10.0, p.x * 10.0, p.y * 10.0, bb):
            out.append(e)
    return out


def near(a, b, tol=0.05):
    return abs(a - b) < tol


# =====================================================================
# parts
# =====================================================================
def make_body(root):
    comp = new_comp(root, 'Body')
    body = shell(comp, 0.0, RING_H_ZONE, SEAM_Z, NEW)
    body.name = 'Body'
    shell(comp, WALL, FLOOR_TOP_Z, SEAM_Z + 1.0, CUT, body)
    # locating ribs from the walls to the bottle (only where there is a real gap)
    rib_z0 = FLOOR_TOP_Z + RIB_Z0_ABOVE_FLOOR
    for ang, w in ((180.0, REAR_RIB_W), (60.0, VRIB_W), (-60.0, VRIB_W)):
        dist = ray_hit(E, 0.0, ang, soft_z(WALL, rib_z0, step=0.3))
        h = dist - RB
        if h < 0.4:
            continue      # bottle sits straight against the wall here
        n = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
        t = (-n[1], n[0])
        a0, a1 = RB, dist + 0.5
        pts = [(E + n[0] * a0 + t[0] * w / 2.0, n[1] * a0 + t[1] * w / 2.0),
               (E + n[0] * a1 + t[0] * w / 2.0, n[1] * a1 + t[1] * w / 2.0),
               (E + n[0] * a1 - t[0] * w / 2.0, n[1] * a1 - t[1] * w / 2.0),
               (E + n[0] * a0 - t[0] * w / 2.0, n[1] * a0 - t[1] * w / 2.0)]
        rib = prism(comp, pts, rib_z0, RIB_Z1 - rib_z0, NEW).bodies.item(0)
        clip_join(comp, body, rib, rib_z0 - 1.0, RIB_Z1 + 1.0)
    # floor ring that centres the bottle bottom
    annulus(comp, E, 0.0, RB, RB + FLOOR_RING_W, FLOOR_TOP_Z - 0.2, FLOOR_RING_H + 0.2, JOIN, body)
    # blind holes for the hub locating pins (from below)
    s = xy(comp, RING_H_ZONE - 0.5)
    for a in PIN_ANGLES:
        s.circle(PIN_R * math.cos(math.radians(a)), PIN_R * math.sin(math.radians(a)), (PIN_D + PIN_HOLE_CLR) / 2.0)
    extrude(comp, s.all_profiles(), PIN_H + 0.5 + 0.3, CUT, body)
    # detent magnet pocket(s), open downward, above the ring's corner magnets
    s = xy(comp, RING_H_ZONE - 0.5)
    for a in MAG_ANGLES[:max(1, min(3, BODY_MAGNETS))]:
        s.circle(MAG_R * math.cos(math.radians(a)), MAG_R * math.sin(math.radians(a)), MAG_POCKET_D / 2.0)
    extrude(comp, s.all_profiles(), MAG_POCKET_H + 0.5, CUT, body)
    return comp


def make_top_module(root):
    comp = new_comp(root, 'Top_Module')
    body = shell(comp, 0.0, SEAM_Z, RIM_HI + 2.0, NEW)
    body.name = 'Top_Module'
    # slanted top: cut everything above the rim plane (sketch on XZ, cut through all)
    sk = comp.sketches.add(comp.xZConstructionPlane)
    sk.isVisible = False
    big = 100.0
    xa, xb = XMIN - big, XMAX + big
    pts = [(xa, top_plane_z(xa)), (xb, top_plane_z(xb)), (xb, RIM_HI + big), (xa, RIM_HI + big)]
    P = [sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), 0, cm(z))) for x, z in pts]
    lines = sk.sketchCurves.sketchLines
    l0 = lines.addByTwoPoints(P[0], P[1])
    l1 = lines.addByTwoPoints(l0.endSketchPoint, P[2])
    l2 = lines.addByTwoPoints(l1.endSketchPoint, P[3])
    lines.addByTwoPoints(l2.endSketchPoint, l0.startSketchPoint)
    ei = comp.features.extrudeFeatures.createInput(sk.profiles.item(0), CUT)
    ei.setSymmetricExtent(VI(big), True)
    ei.participantBodies = [body]
    comp.features.extrudeFeatures.add(ei)
    shell(comp, WALL, SEAM_Z - 0.5, TRAY_FLOOR_BOT, CUT, body)
    # collar tying the lip to the skirt, then the lip that drops into the Body (1 mm overlap so it merges)
    ring_z(comp, WALL - 0.5, LIP_IN_D, SEAM_Z, 3.0, JOIN, body)
    s = xy(comp, SEAM_Z - LIP_H)                      # lip uses the seam outline all the way down
    s.spline(soft_z(LIP_OUT_D, SEAM_Z))
    s.spline(soft_z(LIP_IN_D, SEAM_Z))
    extrude(comp, s.prof('min'), LIP_H + 1.0, JOIN, body)
    # tray recess: loft from the low rim (inset TRAY_RIM_INSET) down to the floor outline,
    # then straight up through the slanted rim
    s1 = xy(comp, RIM_LO)
    s1.spline(soft_z(TRAY_RIM_INSET, RIM_LO, BTN_R))
    s2 = xy(comp, TRAY_FLOOR_TOP)
    s2.spline(soft_z(TRAY_FLOOR_INSET, TRAY_FLOOR_TOP, BTN_R))
    loft(comp, s1.prof(), s2.prof(), CUT, body)
    s3 = xy(comp, RIM_LO - 0.01)
    s3.spline(soft_z(TRAY_RIM_INSET, RIM_LO, BTN_R))
    extrude(comp, s3.prof(), RIM_HI - RIM_LO + 1.0, CUT, body)
    head = soft_z(0.0, RIM_LO, step=0.3)
    fillet(comp, edges_where(body, lambda z0, z1, x, y, bb: near(z0, TRAY_FLOOR_TOP) and near(z1, TRAY_FLOOR_TOP)),
           TRAY_FLOOR_R, 'tray floor')
    on_rim = lambda z, x: abs(z - top_plane_z(x)) < 0.1
    fillet(comp, edges_where(body, lambda z0, z1, x, y, bb: on_rim(bb.minPoint.z * 10.0, bb.minPoint.x * 10.0)
                             and on_rim(bb.maxPoint.z * 10.0, bb.maxPoint.x * 10.0)
                             and dist_to_outline(x, y, head) < 0.5), RIM_OUTER_R, 'rim outer edge')
    fillet(comp, edges_where(body, lambda z0, z1, x, y, bb: on_rim(bb.minPoint.z * 10.0, bb.minPoint.x * 10.0)
                             and on_rim(bb.maxPoint.z * 10.0, bb.maxPoint.x * 10.0)
                             and dist_to_outline(x, y, head) > 1.5), TRAY_LIP_R, 'rim inner edge')
    # triangular hole for the plunger stem
    prism(comp, tri_pts(E, 0.0, STEM_IN + STEM_CLR), TRAY_FLOOR_BOT - 0.5, TRAY_FLOOR_T + 1.0, CUT, body)
    chamfer(comp, edges_where(body, lambda z0, z1, x, y, bb: (near(z0, z1) and (near(z0, TRAY_FLOOR_BOT) or near(z0, TRAY_FLOOR_TOP)))
                              and near_stem(x, y)), STEM_CHAMFER, 'stem hole')
    # guide sleeve hanging under the tray floor
    annulus(comp, E, 0.0, SLEEVE_ID / 2.0, SLEEVE_ID / 2.0 + SLEEVE_WALL, SLEEVE_BOT,
            TRAY_FLOOR_BOT - SLEEVE_BOT + 0.3, JOIN, body)
    # collar locator plate
    s = xy(comp, LOC_Z0)
    s.spline(soft_z(WALL - 0.5, LOC_Z0 + LOC_T))
    s.circle(E, 0.0, COLLAR_D / 2.0 + LOC_CLR)
    extrude(comp, s.prof('max'), LOC_T, JOIN, body)
    # drain hole in the plate, under the nozzle corner, so mist caught on the inner wall runs down
    xd = 0.5 * (E + COLLAR_D / 2.0 + LOC_CLR + NOZZLE_X_IN)
    if DRAIN_D > 0 and xd + DRAIN_D / 2.0 < NOZZLE_X_IN and xd - DRAIN_D / 2.0 > E + COLLAR_D / 2.0 + LOC_CLR:
        cylinder(comp, xd, 0.0, DRAIN_D / 2.0, LOC_Z0 - 0.5, LOC_T + 1.0, CUT, body)
    # spray path inside: clearance cone from inside the sleeve to just short of the wall (opens the sleeve)
    sa, sb = yz(comp, CONE_X0), yz(comp, CONE_X1)
    for sk_, x in ((sa, CONE_X0), (sb, CONE_X1)):
        hw, zl, zh = spray_box(x)
        sk_.rect(-hw, zl, hw, min(zh, TRAY_FLOOR_BOT - 0.01))
    loft(comp, sa.prof(), sb.prof(), CUT, body)
    # small rounded-rectangle nozzle opening through the corner wall
    xw = NOZZLE_X_OUT + 1.0
    s = yz(comp, xw)
    s.rounded_rect(0.0, NOZZLE_ZC, NOZZLE_W, NOZZLE_H, NOZZLE_R)
    extrude(comp, s.prof(), xw - NOZZLE_X_IN + 0.5, CUT, body, negative=True)
    return comp


def cut_above(comp, body, z_at):
    """Cut everything above the plane z = z_at(x) (linear in x, level in y)."""
    sk = comp.sketches.add(comp.xZConstructionPlane)
    sk.isVisible = False
    big = 100.0
    xa, xb = XMIN - big, XMAX + big
    pts = [(xa, z_at(xa)), (xb, z_at(xb)), (xb, H_MAX + big), (xa, H_MAX + big)]
    P = [sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), 0, cm(z))) for x, z in pts]
    lines = sk.sketchCurves.sketchLines
    l0 = lines.addByTwoPoints(P[0], P[1])
    l1 = lines.addByTwoPoints(l0.endSketchPoint, P[2])
    l2 = lines.addByTwoPoints(l1.endSketchPoint, P[3])
    lines.addByTwoPoints(l2.endSketchPoint, l0.startSketchPoint)
    ei = comp.features.extrudeFeatures.createInput(sk.profiles.item(0), CUT)
    ei.setSymmetricExtent(VI(big), True)
    ei.participantBodies = [body]
    comp.features.extrudeFeatures.add(ei)


def cut_dish(comp, body):
    """Revolve a half disc on the XZ plane about the dish axis -> sphere, cut it from the cap."""
    cx, cz, R = dish_sphere()
    a = math.atan((RIM_HI - RIM_LO) / (XH1 - XH0))
    ax, az = -math.sin(a), math.cos(a)                  # axis direction (slope normal)
    px, pz = az, -ax                                     # perpendicular in XZ
    sk = comp.sketches.add(comp.xZConstructionPlane)
    sk.isVisible = False
    P = lambda x, z: sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), 0, cm(z)))
    p0, p1 = P(cx - ax * R, cz - az * R), P(cx + ax * R, cz + az * R)
    pm = P(cx + px * R, cz + pz * R)
    axis = sk.sketchCurves.sketchLines.addByTwoPoints(p0, p1)
    sk.sketchCurves.sketchArcs.addByThreePoints(axis.startSketchPoint, pm, axis.endSketchPoint)
    ri = comp.features.revolveFeatures.createInput(sk.profiles.item(0), axis, CUT)
    ri.setAngleExtent(False, adsk.core.ValueInput.createByString('360 deg'))
    ri.participantBodies = [body]
    comp.features.revolveFeatures.add(ri)


def chamfer(comp, edges, d, label):
    if d <= 0 or not edges:
        return
    col = adsk.core.ObjectCollection.create()
    for e in edges:
        col.add(e)
    try:
        try:
            ci = comp.features.chamferFeatures.createInput2()
            ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(col, VI(d), True)
        except Exception:
            ci = comp.features.chamferFeatures.createInput(col, True)
            ci.setToEqualDistance(VI(d))
        comp.features.chamferFeatures.add(ci)
    except Exception:
        WARN.append('Chamfer "%s" (%.1f) failed; add it by hand.' % (label, d))


def near_stem(x, y):
    return math.hypot(x - E, y) < 2.5 * (STEM_IN + STEM_CLR) + 1.0


def slanted_face_edges(body):
    """Edges of the planar face that is tilted about Y (the slanted top)."""
    for f in body.faces:
        if f.geometry.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType:
            continue
        ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
        if n.z > 0.5 and abs(n.x) > 1e-3:
            return [e for e in f.edges]
    return []


def make_plunger(root):
    comp = new_comp(root, 'Plunger')
    r_bore = (ACT_D + SOCKET_FIT) / 2.0
    body = annulus(comp, E, 0.0, r_bore, SOCKET_OD / 2.0, SOCKET_BOT, SOCKET_DEPTH, NEW).bodies.item(0)
    body.name = 'Plunger'
    annulus(comp, E, 0.0, SOCKET_OD / 2.0 - 0.3, FLANGE_R, SOCKET_BOT, FLANGE_T, JOIN, body)
    cylinder(comp, E, 0.0, SOCKET_OD / 2.0, ACT_TOP_Z - 0.01, TOPPLATE_T + 0.01, JOIN, body)
    stem_z0 = ACT_TOP_Z + TOPPLATE_T - 0.2
    stem_z1 = CAP_BOT + CAP_POCKET_DEPTH - 0.2
    prism(comp, tri_pts(E, 0.0, STEM_IN), stem_z0, stem_z1 - stem_z0, JOIN, body)
    chamfer(comp, edges_where(body, lambda z0, z1, x, y, bb: near(z0, stem_z1) and near(z1, stem_z1)),
            STEM_CHAMFER, 'stem tip')
    s = xy(comp, ORIFICE_Z - WIN_H / 2.0)
    s.rect(E + r_bore - 1.0, -WIN_W / 2.0, E + SOCKET_OD / 2.0 + 1.0, WIN_W / 2.0)
    extrude(comp, s.prof(), WIN_H, CUT, body)
    return comp


def make_cap(root):
    comp = new_comp(root, 'Button_Cap')
    s = xy(comp, CAP_BOT)
    s.spline(soft_z(BTN_D, CAP_BOT, BTN_R))
    if SLANT_CAP:
        body = extrude(comp, s.prof(), cap_plane_z(XMAX) - CAP_BOT + 2.0, NEW).bodies.item(0)
        body.name = 'Button_Cap'
        cut_above(comp, body, cap_plane_z)
        fillet(comp, slanted_face_edges(body), CAP_TOP_R, 'cap top edge')
        if DISH_D > 0:
            try:
                cut_dish(comp, body)
            except Exception:
                WARN.append('Finger dish cut failed; add a %.0f mm x %.1f mm spherical dish by hand.' % (DISH_D, DISH_DEPTH))
    else:
        body = extrude(comp, s.prof(), CAP_T, NEW).bodies.item(0)
        body.name = 'Button_Cap'
        fillet(comp, edges_where(body, lambda z0, z1, x, y, bb: near(z0, CAP_TOP) and near(z1, CAP_TOP)),
               CAP_TOP_R, 'cap top edge')
    prism(comp, tri_pts(E, 0.0, STEM_IN + CAP_POCKET_CLR), CAP_BOT - 0.5, CAP_POCKET_DEPTH + 0.5, CUT, body)
    chamfer(comp, edges_where(body, lambda z0, z1, x, y, bb: near(z0, CAP_BOT) and near(z1, CAP_BOT)
                              and near_stem(x, y)), STEM_CHAMFER, 'cap pocket mouth')
    return comp


def make_ring(root):
    comp = new_comp(root, 'Base_Ring')
    body = shell(comp, 0.0, 0.0, RING_H, NEW)
    body.name = 'Base_Ring'
    cylinder(comp, 0.0, 0.0, RING_BORE / 2.0, -0.5, RING_H + 1.0, CUT, body)
    cylinder(comp, 0.0, 0.0, RING_CB_D / 2.0, -0.5, RING_CB_DEPTH + 0.5, CUT, body)
    # detent magnet pockets in the top face, one per corner
    s = xy(comp, RING_H - MAG_POCKET_H)
    for a in MAG_ANGLES:
        s.circle(MAG_R * math.cos(math.radians(a)), MAG_R * math.sin(math.radians(a)), MAG_POCKET_D / 2.0)
    extrude(comp, s.all_profiles(), MAG_POCKET_H + 0.5, CUT, body)
    # 1 / 2 / 3 square marks, stacked vertically on the three corners
    zc = RING_H / 2.0
    for i, a in enumerate((0.0, 120.0, 240.0)):
        cnt = i + 1
        c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
        xm = XMAX * scale(zc)
        loc = [(xm - MARK_DEPTH, -MARK_SIZE / 2.0), (xm + 1.0, -MARK_SIZE / 2.0),
               (xm + 1.0, MARK_SIZE / 2.0), (xm - MARK_DEPTH, MARK_SIZE / 2.0)]
        pts = [(x * c - y * sn, x * sn + y * c) for (x, y) in loc]
        for j in range(cnt):
            z0 = zc + (j - (cnt - 1) / 2.0) * MARK_PITCH - MARK_SIZE / 2.0
            prism(comp, pts, z0, MARK_SIZE, CUT, body)
    return comp


def make_hub(root):
    comp = new_comp(root, 'Base_Hub')
    body = cylinder(comp, 0.0, 0.0, HUB_FLANGE_D / 2.0, 0.0, HUB_FLANGE_T, NEW).bodies.item(0)
    body.name = 'Base_Hub'
    cylinder(comp, 0.0, 0.0, SPIGOT_D / 2.0, HUB_FLANGE_T - 0.2, RING_H_ZONE - HUB_FLANGE_T + 0.2, JOIN, body)
    s = xy(comp, RING_H_ZONE - 0.01)
    for a in PIN_ANGLES:
        s.circle(PIN_R * math.cos(math.radians(a)), PIN_R * math.sin(math.radians(a)), PIN_D / 2.0)
    extrude(comp, s.all_profiles(), PIN_H + 0.01, JOIN, body)
    return comp


def make_shims(root):
    comp = new_comp(root, 'Shims')
    for i, t in enumerate(SHIM_TS):
        b = cylinder(comp, SHIM_X0 + i * (SHIM_D + 5.0), 0.0, SHIM_D / 2.0, 0.0, t, NEW).bodies.item(0)
        b.name = 'Shim_%.1f' % t
    return comp


def make_ref_bottle(root):
    comp = new_comp(root, 'REF_Bottle')
    b = cylinder(comp, E, 0.0, BOTTLE_OD / 2.0, BOTTLE_Z0, BODY_H, NEW).bodies.item(0)
    b.name = 'REF_Bottle'
    cz0 = min(BODY_TOP_Z, COLLAR_Z0)
    cylinder(comp, E, 0.0, COLLAR_D / 2.0, cz0 - 0.01, COLLAR_Z1 - cz0 + 0.01, JOIN, b)
    cylinder(comp, E, 0.0, ACT_D / 2.0, ACT_Z0 - 0.01, ACT_H + 0.01, JOIN, b)
    s = xy(comp, ORIFICE_Z - 0.5)
    s.rect(ORIFICE_X - 0.5, -0.5, ORIFICE_X + 0.5, 0.5)
    extrude(comp, s.prof(), 1.0, JOIN, b)
    return comp


# =====================================================================
# clearance of the curved wall to what is inside
# =====================================================================
def inner_envelope():
    """(name, z0, z1, radius about the bottle axis) of everything the inner wall must clear."""
    return [
        ('bottle body', BOTTLE_Z0, BODY_TOP_Z, BOTTLE_OD / 2.0 + BOTTLE_CLR),
        ('pump collar', COLLAR_Z0, COLLAR_Z1, COLLAR_D / 2.0 + BOTTLE_CLR),
        ('locator plate (2 mm ring)', LOC_Z0, LOC_Z0 + LOC_T, COLLAR_D / 2.0 + LOC_CLR + 2.0),
        ('plunger flange', SOCKET_BOT - PUMP_STROKE, SOCKET_BOT + FLANGE_T, FLANGE_R + 0.5),
        ('plunger socket', SOCKET_BOT - PUMP_STROKE, ACT_TOP_Z + TOPPLATE_T, SOCKET_OD / 2.0 + 0.5),
        ('guide sleeve', SLEEVE_BOT, TRAY_FLOOR_BOT, SLEEVE_ID / 2.0 + SLEEVE_WALL),
    ]


def clearance():
    """Worst gap (mm) between the inner wall and the envelope, with where it happens."""
    worst = (1e9, '', 0.0)
    for name, z0, z1, r in inner_envelope():
        n = max(2, int((z1 - z0) / 1.0))
        for i in range(n + 1):
            z = z0 + (z1 - z0) * i / n
            g = dist_to_outline(E, 0.0, soft_z(WALL, z, step=0.5)) - r
            if g < worst[0]:
                worst = (g, name, z)
    return worst


# =====================================================================
# sanity report
# =====================================================================
def report():
    lines, warn = [], []
    in_bt = soft_z(WALL, BODY_TOP_Z - 1.0, step=0.3)          # narrowest wall around the bottle
    gaps = {ang: ray_hit(E, 0.0, ang, in_bt) - BOTTLE_OD / 2.0 for ang in (180.0, 60.0, -60.0)}
    min_gap = min(dist_to_outline(E + BOTTLE_OD / 2.0 * math.cos(math.radians(a)),
                                  BOTTLE_OD / 2.0 * math.sin(math.radians(a)), in_bt)
                  for a in range(-90, 91, 2))
    lines.append('Outline W%.1f x D%.1f, R%.0f corners; total height %.1f (cap top), rim %.1f'
                 % (WIDTH, DEPTH, CORNER_R, CAP_TOP, RIM_Z))
    lines.append('Raised floor under the bottle %.1f mm (rim target %.0f)' % (RISER, RIM_TARGET))
    lines.append('Bottle axis x %.1f; bottle z %.1f..%.1f; collar z %.1f..%.1f'
                 % (E, BOTTLE_Z0, ACT_TOP_Z, COLLAR_Z0, COLLAR_Z1))
    lines.append('Bottle to walls: rear %.1f, side long faces %.2f (closest anywhere %.2f)'
                 % (gaps[180.0], gaps[60.0], min_gap))
    lines.append('Orifice z %.1f at rest, %.1f pressed; %.1f mm inside the corner surface'
                 % (ORIFICE_Z, ORIFICE_Z - PUMP_STROKE, NOZZLE_X_OUT - ORIFICE_X))
    cg, cn, cz = clearance()
    if PROFILE == 'taper':
        lines.append('Curved outline (taper, no waist): W%.1f at the bottom, W%.1f at the bottle top (z %.0f), '
                     'head W%.1f from z %.0f' % (WIDTH * scale(0), WIDTH * scale(BODY_TOP_Z), BODY_TOP_Z,
                                                 WIDTH * HEAD_S, HEAD_Z))
    else:
        lines.append('Curved outline: straight to z %.0f, waist %.0f%% (W%.1f) at z %.0f, head %.0f%% (W%.1f) from z %.0f'
                     % (SHOULDER_Z, 100 * NECK_S, WIDTH * NECK_S, NECK_Z, 100 * HEAD_S, WIDTH * HEAD_S, HEAD_Z))
    lines.append('Rim slants %.1f mm: z %.1f at the back, %.1f at the nozzle corner' % (TOP_DROP, RIM_LO, RIM_HI))
    lines.append('Tightest inner-wall clearance %.2f mm (%s, z %.0f)' % (cg, cn, cz))
    lines.append('Nozzle opening %.1f x %.1f R%.1f, centre z %.1f (%.1f below the rim)'
                 % (NOZZLE_W, NOZZLE_H, NOZZLE_R, NOZZLE_ZC, RIM_Z - NOZZLE_ZC))
    lines.append('Roughly %.0f%% of the spray leaves through it; the rest lands inside and drains down'
                 % (100.0 * nozzle_share()))
    lines.append('Tray depth %.1f; cap %.1f proud at rest, %.1f above the tray floor when pressed'
                 % (RIM_Z - TRAY_FLOOR_TOP, CAP_PROUD, CAP_STROKE_MARGIN))
    lines.append('Seam z %.0f: Body %.0f tall, Top_Module %.1f tall; lip bottom %.1f vs bottle body top %.1f'
                 % (SEAM_Z, SEAM_Z - RING_H_ZONE, RIM_Z - SEAM_Z, SEAM_Z - LIP_H, BODY_TOP_Z))
    rp = MAG_POCKET_D / 2.0
    mag_out = min(dist_to_outline(MAG_R + rp * math.cos(math.radians(a)), rp * math.sin(math.radians(a)), OUT_FINE)
                  for a in range(0, 360, 5))
    mag_bore = MAG_R - rp - RING_BORE / 2.0
    gap = 2.0 * MAG_RECESS + RING_AX_CLR
    lines.append('Magnet detent: %d ring + %d body magnets D%.0fx%.1f at r %.1f; face gap %.1f mm'
                 % (3, max(1, min(3, BODY_MAGNETS)), MAG_D, MAG_H, MAG_R, gap))
    lines.append('Magnet pocket walls: to outside %.1f, to the bore %.1f; Body floor above the magnet %.1f'
                 % (mag_out, mag_bore, FLOOR_T + RISER - MAG_POCKET_H))
    lines.append('Base ring wall at the long faces (counterbore) %.1f'
                 % (dist_to_outline(0, 0, OUT_FINE) - RING_CB_D / 2.0))
    if DISH_D > 0:
        cap_o = soft_z(BTN_D, CAP_BOT, BTN_R, step=0.3)
        dm = min(dist_to_outline(E + DISH_D / 2 * math.cos(math.radians(a)), DISH_D / 2 * math.sin(math.radians(a)), cap_o)
                 for a in range(0, 360, 5))
        lines.append('Finger dish D%.0f x %.1f deep over the plunger; rim of the dish %.1f mm from the cap edge'
                     % (DISH_D, DISH_DEPTH, dm))
    cw = cap_wall()
    lines.append('Button cap wall around the stem pocket %.1f mm' % cw)
    if cw < 1.2:
        warn.append('Button cap too small around the stem: raise HEAD_S or change STEM_ROT.')
    if cg < 0.3:
        warn.append('Curved wall too tight at %s (z %.0f): raise NECK_S / HEAD_S or move SHOULDER_Z up.' % (cn, cz))
    if HEAD_Z > TRAY_FLOOR_TOP:
        warn.append('HEAD_Z is above the tray floor: the tray walls would not be straight.')
    if min_gap < BOTTLE_CLR - 0.05:
        warn.append('Bottle closer than BOTTLE_CLR to a wall: lower BOTTLE_OFFSET.')
    if NOZZLE_ZC + NOZZLE_H / 2.0 > TRAY_FLOOR_BOT - 0.5:
        warn.append('Nozzle opening runs into the tray floor.')
    if NOZZLE_X_IN < E + SLEEVE_ID / 2.0 + SLEEVE_WALL + 0.5:
        warn.append('Nozzle cut reaches the sleeve: make the opening narrower.')
    if SEAM_Z - LIP_H < BODY_TOP_Z + 1.5:
        warn.append('Top_Module lip reaches down to the bottle shoulder: raise SEAM_Z.')
    if LOC_Z0 < COLLAR_Z0 + 2.0 or LOC_Z0 + LOC_T > COLLAR_Z1 - 2.0:
        warn.append('Locator plate is not on the pump collar: move LOC_Z0.')
    if SOCKET_BOT - PUMP_STROKE - COLLAR_Z1 < 1.0:
        warn.append('Socket would hit the pump collar when pressed: shorten SOCKET_DEPTH.')
    if mag_out < 1.0 or mag_bore < 1.0:
        warn.append('Magnet pockets too close to the outside or the bore: adjust MAG_R.')
    if FLOOR_T - MAG_POCKET_H < 0.6:
        warn.append('Body floor too thin over the magnet: raise FLOOR_T.')
    if MAG_POCKET_H > RING_H - RING_CB_DEPTH - 1.0:
        warn.append('Ring magnet pockets reach the counterbore.')
    return '\n'.join(lines + ([''] + ['WARNING: ' + w for w in warn] if warn else []))


# =====================================================================
def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        if not isinstance(app.activeProduct, adsk.fusion.Design):
            app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root = design.rootComponent
        del WARN[:]
        builders = [('Body', make_body), ('Top_Module', make_top_module), ('Plunger', make_plunger),
                    ('Button_Cap', make_cap), ('Base_Ring', make_ring), ('Base_Hub', make_hub),
                    ('Shims', make_shims)]
        if SHOW_REFERENCE:
            builders.append(('REF_Bottle', make_ref_bottle))
        failed = []
        for name, fn in builders:
            try:
                fn(root)
            except Exception:
                failed.append('%s:\n%s' % (name, traceback.format_exc(limit=2)))
        msg = 'TriSpray S works-like parts built.\n\n' + report()
        if WARN:
            msg += '\n\n' + '\n'.join('NOTE: ' + w for w in WARN)
        if failed:
            msg += '\n\nFAILED PARTS (the rest were built):\n' + '\n'.join(failed)
        ui.messageBox(msg)
    except Exception:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))


# =====================================================================
# Plain-Python STL export (numpy + manifold3d) -- same parameters and outlines
# =====================================================================
def _m3():
    import manifold3d
    return manifold3d


def _resample(pts, n=192):
    """Outline as n points on rays from O (all outlines here are star-shaped about O)."""
    out = []
    for k in range(n):
        a = 360.0 * k / n
        t = ray_hit(0.0, 0.0, a, pts)
        out.append((t * math.cos(math.radians(a)), t * math.sin(math.radians(a))))
    return out


def _loft(rings):
    """Closed solid through [(z, ring)] (rings resampled to the same count), flat ends."""
    import numpy as np
    m3 = _m3()
    n = len(rings[0][1])
    V, F = [], []
    for z, ring in rings:
        V += [(x, y, z) for x, y in ring]
    R = len(rings)
    for k in range(R - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            c, d = (k + 1) * n + (i + 1) % n, (k + 1) * n + i
            F += [(a, b, c), (a, c, d)]
    cb = len(V); V.append((0.0, 0.0, rings[0][0]))
    F += [(cb, (i + 1) % n, i) for i in range(n)]
    ct = len(V); V.append((0.0, 0.0, rings[-1][0]))
    L = (R - 1) * n
    F += [(ct, L + i, L + (i + 1) % n) for i in range(n)]
    mesh = m3.Mesh(vert_properties=np.array(V, np.float32), tri_verts=np.array(F, np.uint32))
    return m3.Manifold(mesh)


def _loft3(rows, c_bot, c_top):
    """Closed solid through rows of 3D points (same count per row), fanned to the two centres."""
    import numpy as np
    m3 = _m3()
    n = len(rows[0])
    V = [p for row in rows for p in row]
    F = []
    R = len(rows)
    for k in range(R - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            c, d = (k + 1) * n + (i + 1) % n, (k + 1) * n + i
            F += [(a, b, c), (a, c, d)]
    cb = len(V); V.append(c_bot)
    F += [(cb, (i + 1) % n, i) for i in range(n)]
    ct = len(V); V.append(c_top)
    L = (R - 1) * n
    F += [(ct, L + i, L + (i + 1) % n) for i in range(n)]
    return m3.Manifold(m3.Mesh(vert_properties=np.array(V, np.float32), tri_verts=np.array(F, np.uint32)))


def _rounded_top(d, z0, ztop, r, corner_r=CORNER_R, steps=10):
    """Head-scale prism (outline offset d) from z0 up to the plane ztop(x), its top edge rounded
    with radius r. Only valid above HEAD_Z, where the outline no longer changes with height."""
    zh = max(z0, HEAD_Z) + 1.0
    base = _resample(soft_z(d, zh, corner_r))
    tops = [ztop(x) for x, _ in base]
    rows = [[(x, y, z0) for x, y in base]]
    for t in (0.25, 0.5, 0.75, 1.0):
        rows.append([(x, y, z0 + (zt - r - z0) * t) for (x, y), zt in zip(base, tops)])
    if r > 0:
        for a in [math.pi / 2 * k / steps for k in range(1, steps + 1)]:
            ring = _resample(soft_z(d + r - r * math.cos(a), zh, corner_r))
            rows.append([(x, y, zt - r + r * math.sin(a)) for (x, y), zt in zip(ring, tops)])
    return _loft3(rows, (0.0, 0.0, z0), (0.0, 0.0, ztop(0.0)))


def _flared_cut(d, z0, ztop, r, corner_r, steps=8, above=3.0):
    """Cutter: outline offset d from z0 up to the plane ztop(x), flaring out with radius r at the
    plane (rounds the edge it cuts), then straight up `above` mm."""
    zh = max(z0, HEAD_Z) + 1.0
    base = _resample(soft_z(d, zh, corner_r))
    tops = [ztop(x) for x, _ in base]
    rows = [[(x, y, z0) for x, y in base], [(x, y, zt - r) for (x, y), zt in zip(base, tops)]]
    for a in [math.pi / 2 * k / steps for k in range(1, steps + 1)]:
        ring = _resample(soft_z(d - r + r * math.cos(a), zh, corner_r))
        rows.append([(x, y, zt - r + r * math.sin(a)) for (x, y), zt in zip(ring, tops)])
    last = _resample(soft_z(d - r, zh, corner_r))
    rows.append([(x, y, zt + above) for (x, y), zt in zip(last, tops)])
    return _loft3(rows, (0.0, 0.0, z0), (0.0, 0.0, ztop(0.0) + above))


def _shell(d, z0, z1, corner_r=CORNER_R, step=1.5):
    zs = sorted(set([z0, z1] + [z for z in loft_z(z0, z1, step) if z0 < z < z1]))
    return _loft([(z, _resample(soft_z(d, z, corner_r))) for z in zs])


def _prism(pts, z0, h):
    m3 = _m3()
    cs = m3.CrossSection([[tuple(p) for p in pts]], m3.FillRule.EvenOdd)
    return cs.extrude(h).translate((0.0, 0.0, z0))


def _cyl(cx, cy, r, z0, h, seg=96):
    return _m3().Manifold.cylinder(h, r, r, seg).translate((cx, cy, z0))


def _annulus(cx, cy, r0, r1, z0, h):
    return _cyl(cx, cy, r1, z0, h) - _cyl(cx, cy, r0, z0 - 0.5, h + 1.0)


def _tri_frustum(r_a, z_a, r_b, z_b):
    """Convex hull of the stem triangle (inradius r_a) at z_a and (inradius r_b) at z_b."""
    return _hull([(x, y, z_a) for x, y in tri_pts(E, 0.0, r_a)] + [(x, y, z_b) for x, y in tri_pts(E, 0.0, r_b)])


def _hull(pts):
    import numpy as np
    return _m3().Manifold.hull_points(np.array(pts, float))


def _below_rim():
    """Convex block under the slanted rim plane (to trim the Top_Module)."""
    big = 200.0
    xa, xb = XMIN - 60, XMAX + 60
    pts = []
    for x in (xa, xb):
        for y in (-60.0, 60.0):
            pts += [(x, y, SEAM_Z - big), (x, y, top_plane_z(x))]
    return _hull(pts)


def _rounded_rect_x(x_out, cy, cz, w, h, r, length):
    """Rounded rectangle in the YZ plane at x_out, extruded toward -X by length."""
    m3 = _m3()
    r = min(r, 0.45 * min(w, h))
    cs = m3.CrossSection.square((w - 2 * r, h - 2 * r), True).offset(r, m3.JoinType.Round, 2.0, 32)
    tool = cs.extrude(length)
    return tool.transform([[0, 0, -1, x_out], [1, 0, 0, cy], [0, 1, 0, cz]])


def build_print_parts():
    parts = {}
    # ---------- Body ----------
    b = _shell(0.0, RING_H_ZONE, SEAM_Z) - _shell(WALL, FLOOR_TOP_Z, SEAM_Z + 1.0)
    rib_z0 = FLOOR_TOP_Z + RIB_Z0_ABOVE_FLOOR
    for ang, w in ((180.0, REAR_RIB_W), (60.0, VRIB_W), (-60.0, VRIB_W)):
        dist = ray_hit(E, 0.0, ang, soft_z(WALL, rib_z0, step=0.3))
        if dist - RB < 0.4:
            continue
        n = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
        t = (-n[1], n[0])
        a0, a1 = RB, dist + 0.5
        pts = [(E + n[0] * a0 + t[0] * w / 2, n[1] * a0 + t[1] * w / 2),
               (E + n[0] * a1 + t[0] * w / 2, n[1] * a1 + t[1] * w / 2),
               (E + n[0] * a1 - t[0] * w / 2, n[1] * a1 - t[1] * w / 2),
               (E + n[0] * a0 - t[0] * w / 2, n[1] * a0 - t[1] * w / 2)]
        b = b + (_prism(pts, rib_z0, RIB_Z1 - rib_z0) ^ _shell(0.0, rib_z0 - 1.0, RIB_Z1 + 1.0))
    b = b + _annulus(E, 0.0, RB, RB + FLOOR_RING_W, FLOOR_TOP_Z - 0.2, FLOOR_RING_H + 0.2)
    for a in PIN_ANGLES:
        b = b - _cyl(PIN_R * math.cos(math.radians(a)), PIN_R * math.sin(math.radians(a)),
                     (PIN_D + PIN_HOLE_CLR) / 2.0, RING_H_ZONE - 0.5, PIN_H + 0.5 + 0.3)
    for a in MAG_ANGLES[:max(1, min(3, BODY_MAGNETS))]:
        b = b - _cyl(MAG_R * math.cos(math.radians(a)), MAG_R * math.sin(math.radians(a)),
                     MAG_POCKET_D / 2.0, RING_H_ZONE - 0.5, MAG_POCKET_H + 0.5)
    parts['Body'] = b
    # ---------- Top_Module ----------
    if ROUND_TOP:
        outer = _shell(0.0, SEAM_Z, HEAD_Z + 0.5) + _rounded_top(0.0, HEAD_Z, top_plane_z, RIM_OUTER_R)
    else:
        outer = _shell(0.0, SEAM_Z, RIM_HI + 2.0) ^ _below_rim()
    t = outer - _shell(WALL, SEAM_Z - 0.5, TRAY_FLOOR_BOT)
    collar = _prism(_resample(soft_z(WALL - 0.5, SEAM_Z + 3.0)), SEAM_Z, 3.0) - \
        _prism(_resample(soft_z(LIP_IN_D, SEAM_Z)), SEAM_Z - 1, 5.0)
    lip = _prism(_resample(soft_z(LIP_OUT_D, SEAM_Z)), SEAM_Z - LIP_H, LIP_H + 1.0) - \
        _prism(_resample(soft_z(LIP_IN_D, SEAM_Z)), SEAM_Z - LIP_H - 1, LIP_H + 3.0)
    t = t + collar + lip
    tray = _loft([(TRAY_FLOOR_TOP, _resample(soft_z(TRAY_FLOOR_INSET, TRAY_FLOOR_TOP, BTN_R))),
                  (RIM_LO, _resample(soft_z(TRAY_RIM_INSET, RIM_LO, BTN_R)))])
    if ROUND_TOP:
        tray = tray + _flared_cut(TRAY_RIM_INSET, RIM_LO - 0.01, top_plane_z, TRAY_LIP_R, BTN_R)
    else:
        tray = tray + _prism(_resample(soft_z(TRAY_RIM_INSET, RIM_LO, BTN_R)), RIM_LO - 0.01, RIM_HI - RIM_LO + 1.0)
    t = t - tray
    t = t - _prism(tri_pts(E, 0.0, STEM_IN + STEM_CLR), TRAY_FLOOR_BOT - 0.5, TRAY_FLOOR_T + 1.0)
    if STEM_CHAMFER > 0:
        c, r0 = STEM_CHAMFER, STEM_IN + STEM_CLR
        for z_face, sgn in ((TRAY_FLOOR_BOT, 1.0), (TRAY_FLOOR_TOP, -1.0)):
            t = t - _tri_frustum(r0 + c, z_face - sgn * 0.01, r0, z_face + sgn * c)
    t = t + _annulus(E, 0.0, SLEEVE_ID / 2.0, SLEEVE_ID / 2.0 + SLEEVE_WALL, SLEEVE_BOT,
                     TRAY_FLOOR_BOT - SLEEVE_BOT + 0.3)
    t = t + (_prism(_resample(soft_z(WALL - 0.5, LOC_Z0 + LOC_T)), LOC_Z0, LOC_T)
             - _cyl(E, 0.0, COLLAR_D / 2.0 + LOC_CLR, LOC_Z0 - 0.5, LOC_T + 1.0))
    xd = 0.5 * (E + COLLAR_D / 2.0 + LOC_CLR + NOZZLE_X_IN)
    if DRAIN_D > 0 and xd + DRAIN_D / 2.0 < NOZZLE_X_IN and xd - DRAIN_D / 2.0 > E + COLLAR_D / 2.0 + LOC_CLR:
        t = t - _cyl(xd, 0.0, DRAIN_D / 2.0, LOC_Z0 - 0.5, LOC_T + 1.0)
    cone = []
    for x in (CONE_X0, CONE_X1):
        hw, zl, zh = spray_box(x)
        zh = min(zh, TRAY_FLOOR_BOT - 0.01)
        cone += [(x, -hw, zl), (x, hw, zl), (x, -hw, zh), (x, hw, zh)]
    t = t - _hull(cone)
    xw = NOZZLE_X_OUT + 1.0
    t = t - _rounded_rect_x(xw, 0.0, NOZZLE_ZC, NOZZLE_W, NOZZLE_H, NOZZLE_R, xw - NOZZLE_X_IN + 0.5)
    parts['Top_Module'] = t
    # ---------- Plunger ----------
    r_bore = (ACT_D + SOCKET_FIT) / 2.0
    pl = _annulus(E, 0.0, r_bore, SOCKET_OD / 2.0, SOCKET_BOT, SOCKET_DEPTH)
    pl = pl + _annulus(E, 0.0, SOCKET_OD / 2.0 - 0.3, FLANGE_R, SOCKET_BOT, FLANGE_T)
    pl = pl + _cyl(E, 0.0, SOCKET_OD / 2.0, ACT_TOP_Z - 0.01, TOPPLATE_T + 0.01)
    stem_z0 = ACT_TOP_Z + TOPPLATE_T - 0.2
    stem_z1 = CAP_BOT + CAP_POCKET_DEPTH - 0.2
    if STEM_CHAMFER > 0:
        c = STEM_CHAMFER
        pl = pl + _prism(tri_pts(E, 0.0, STEM_IN), stem_z0, stem_z1 - stem_z0 - c) + \
            _tri_frustum(STEM_IN, stem_z1 - c - 0.01, STEM_IN - c, stem_z1)
    else:
        pl = pl + _prism(tri_pts(E, 0.0, STEM_IN), stem_z0, stem_z1 - stem_z0)
    pl = pl - _prism([(E + r_bore - 1.0, -WIN_W / 2), (E + SOCKET_OD / 2 + 1.0, -WIN_W / 2),
                      (E + SOCKET_OD / 2 + 1.0, WIN_W / 2), (E + r_bore - 1.0, WIN_W / 2)],
                     ORIFICE_Z - WIN_H / 2.0, WIN_H)
    parts['Plunger'] = pl
    # ---------- Button_Cap ----------
    if SLANT_CAP:
        cap = _rounded_top(BTN_D, CAP_BOT, cap_plane_z, CAP_TOP_R if ROUND_TOP else 0.0, BTN_R)
    else:
        cap = _prism(_resample(soft_z(BTN_D, CAP_BOT, BTN_R)), CAP_BOT, CAP_T)
    cap = cap - _prism(tri_pts(E, 0.0, STEM_IN + CAP_POCKET_CLR), CAP_BOT - 0.5, CAP_POCKET_DEPTH + 0.5)
    if STEM_CHAMFER > 0:
        r0, c = STEM_IN + CAP_POCKET_CLR, STEM_CHAMFER
        cap = cap - _tri_frustum(r0 + c, CAP_BOT - 0.01, r0, CAP_BOT + c)
    if DISH_D > 0:
        cx, cz, R = dish_sphere()
        cap = cap - _m3().Manifold.sphere(R, 128).translate((cx, 0.0, cz))
    parts['Button_Cap'] = cap
    # ---------- Base_Ring ----------
    rg = _shell(0.0, 0.0, RING_H)
    rg = rg - _cyl(0.0, 0.0, RING_BORE / 2.0, -0.5, RING_H + 1.0)
    rg = rg - _cyl(0.0, 0.0, RING_CB_D / 2.0, -0.5, RING_CB_DEPTH + 0.5)
    for a in MAG_ANGLES:
        rg = rg - _cyl(MAG_R * math.cos(math.radians(a)), MAG_R * math.sin(math.radians(a)),
                       MAG_POCKET_D / 2.0, RING_H - MAG_POCKET_H, MAG_POCKET_H + 0.5)
    zc = RING_H / 2.0
    for i, a in enumerate((0.0, 120.0, 240.0)):
        c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
        xm = XMAX * scale(zc)
        loc = [(xm - MARK_DEPTH, -MARK_SIZE / 2.0), (xm + 1.0, -MARK_SIZE / 2.0),
               (xm + 1.0, MARK_SIZE / 2.0), (xm - MARK_DEPTH, MARK_SIZE / 2.0)]
        pts = [(x * c - y * sn, x * sn + y * c) for (x, y) in loc]
        for j in range(i + 1):
            rg = rg - _prism(pts, zc + (j - i / 2.0) * MARK_PITCH - MARK_SIZE / 2.0, MARK_SIZE)
    parts['Base_Ring'] = rg
    # ---------- Base_Hub ----------
    hb = _cyl(0.0, 0.0, HUB_FLANGE_D / 2.0, 0.0, HUB_FLANGE_T)
    hb = hb + _cyl(0.0, 0.0, SPIGOT_D / 2.0, HUB_FLANGE_T - 0.2, RING_H_ZONE - HUB_FLANGE_T + 0.2)
    for a in PIN_ANGLES:
        hb = hb + _cyl(PIN_R * math.cos(math.radians(a)), PIN_R * math.sin(math.radians(a)),
                       PIN_D / 2.0, RING_H_ZONE - 0.01, PIN_H + 0.01)
    parts['Base_Hub'] = hb
    # ---------- Shims ----------
    for t_ in SHIM_TS:
        parts['Shim_%.1f' % t_] = _cyl(0.0, 0.0, SHIM_D / 2.0, 0.0, t_)
    return parts


def ref_bottle():
    cz0 = min(BODY_TOP_Z, COLLAR_Z0)
    return (_cyl(E, 0.0, BOTTLE_OD / 2.0, BOTTLE_Z0, BODY_H) + _cyl(E, 0.0, COLLAR_D / 2.0, cz0, COLLAR_Z1 - cz0)
            + _cyl(E, 0.0, ACT_D / 2.0, ACT_Z0, ACT_H))


def _write_stl(path, man):
    import struct
    import numpy as np
    m = man.to_mesh()
    V = np.asarray(m.vert_properties)[:, :3].astype(float)
    F = np.asarray(m.tri_verts)
    with open(path, 'wb') as f:
        f.write(b'TriSpray S curved'.ljust(80, b' '))
        f.write(struct.pack('<I', len(F)))
        for a, b, c in F:
            n = np.cross(V[b] - V[a], V[c] - V[a])
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack('<12fH', *n, *V[a], *V[b], *V[c], 0))


if __name__ == '__main__' and adsk is None:
    import sys
    if len(sys.argv) > 1 and sys.argv[1] in ('waist', 'taper'):
        PROFILE = sys.argv[1]
    sub = OUT_DIR or ('print' if PROFILE == 'waist' else 'print_taper')
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), sub)
    os.makedirs(out, exist_ok=True)
    print(report())
    print()
    for name, man in build_print_parts().items():
        _write_stl(os.path.join(out, 'TriSprayS_%s_%s.stl' % (OUT_TAG or ('Curved' if PROFILE == 'waist' else 'Taper'), name)), man)
        bb = man.bounding_box()
        print('%-12s %8.1f cm3  status %s  z %.1f..%.1f' % (name, man.volume() / 1000.0, man.status(), bb[2], bb[5]))
