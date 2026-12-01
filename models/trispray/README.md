# TriSpray S — looks-like silhouette

Outer shape only (one solid), based on the plan outline of `TriSprayWorksLikeS.py`
(soft triangle W56, R22 corners, 1.5 mm crown, nozzle corner toward +X), with:

- **Profile** (`PROFILE`):
  - `'mist'` (default) — like a Febreze Air Mist can: straight body to 120 mm, a smooth
    S-curve into a waisted neck (62 % = 34.7 mm at 176 mm), flaring back to a 40.3 mm head.
  - `'taper'` — widest at the base (56 mm), curving in to 44.8 mm at the top.
- **Slightly slanted top** — rises 6 mm toward the nozzle corner; highest point 200 mm.
- R4 top edge, R3 bottom edge.

| File | Use |
|---|---|
| `TriSpraySilhouette.py` | Fusion 360 script (run on a new, empty design). Also runs as plain Python (numpy, manifold3d) to export the STL. |
| `curvature.html` | Slider page for both profiles with a 3D preview and a bottle-fit check |
| `TriSpraySilhouette.stl` | Mesh export of the same geometry. |
| `preview.png` | Side / front / 3/4 / top render |

Tune `WIDTH` (base), `SCALE_TOP`, `CURVE` (curvature) and `TOP_DROP` (slant) at the top of the script.

Nozzle: 6 × 4 mm R1.5 rounded-rectangle recess, 3 mm deep, on the +X corner at z 176.15
(`NOZZLE_*`). The STL export subtracts it with `manifold3d` (`pip install manifold3d`).
`BELLY` adds an outward bulge at mid-height (fraction of base width).

## Works-like, curved (`TriSprayWorksLikeS_Curved.py`, `print/`)

The functional TriSpray S (all parts of `TriSprayWorksLikeS.py`: Body, Top_Module, Plunger,
Button_Cap, Base_Ring, Base_Hub, Shims) with the curved outside:

- straight body to z 140 (bottle fit and base ring unchanged), S-curve in to a 78 % waist
  (43.7 mm) at z 168, flaring to a 96 % head (53.8 mm) from z 182 for the tray and button;
- rim slants 6 mm, highest at the nozzle corner (200 mm); the button sits at the low back
  side, so the whole internal stack is 6 mm lower than the straight version;
- every inner feature follows the curved outline (wall, lip, locator plate, tray, cap, nozzle).

Why not a deeper waist: the wall has to clear the pump collar + locator plate, the plunger
flange/sleeve and the spray path (min ~0.77), and the button cap has to wrap the plunger's
triangular stem (head >= ~0.95). `report()` prints the clearances; current tightest points:
bottle body 0.32 mm (same as the straight version), sleeve 2.1 mm, cap wall around the stem 1.6 mm.

`python3 TriSprayWorksLikeS_Curved.py` (numpy + manifold3d) writes `print/TriSprayS_Curved_*.stl`,
one per part, in assembly position (re-orient in the slicer; Top_Module prints best upside down,
rim on the bed). Checked: all parts closed/manifold, no part overlaps another at rest or pressed.
The STLs leave out the small cosmetic fillets (rim R2, tray floor R3, cap top R2) that the Fusion
version adds. Magnets, pins, shims and assembly are as in the original script's notes.

## Works-like, tapered — no waist (`TriSprayWorksLikeS_Taper.py`, `print_taper/`)

Same file with `PROFILE = 'taper'`: no neck. The base is wider (68 mm at the bottom) and the
outline curves smoothly in (TAPER_P = 2.5, full low down, rolling in toward the top; 61.1 mm at
the bottle top) to the 53.8 mm head at z 182, straight
above; same 6 mm slanted rim. The base ring tapers with the body (it still turns in 120° steps,
the taper is the same on all three sides) and the ribs reach out to the wider wall, trimmed to the
outer surface so they never poke through the leaning wall.
Checked: tightest bottle clearance 2.6 mm, cap wall around the stem 1.6 mm, no overlaps at rest or
pressed. `python3 TriSprayWorksLikeS_Curved.py taper` writes `print_taper/TriSprayS_Taper_*.stl`.

## Works-like, 10° slant (`TriSprayWorksLikeS_Slant10.py`, `print_slant10/`)

Waist version with:
- rim slanted 10° (9.2 mm across the 52.2 mm head), highest point 200 mm at the nozzle corner;
- rounded top: rim outer edge R3, tray opening R1 (in the STLs as well as in Fusion);
- slanted button: the cap top is cut parallel to the rim (0.5 mm proud of it) with an R2 edge, so it
  is a wedge (6 mm thick at the back) that still travels straight down on the stem;
- HEAD_Z 179 (head straight above the tray floor). The stack is sized so the rim plane over the
  back edge of the button sits CAP_PROUD below the cap.
Checked: bottle 0.32 mm, sleeve 2.06 mm, cap wall around the stem 1.6 mm, nozzle cut clears the
sleeve; no overlaps at rest or pressed.

### Easier press (10° version)
- **Finger dish**: Ø16 × 2 mm spherical scoop in the button top, square to the slope and centred
  over the plunger axis, so the push goes straight down the stem (no tilting / binding).
- **Less stem friction**: stem-hole clearance 0.25 → 0.35 mm, 0.5 mm chamfers on both ends of the
  hole, on the stem tip and on the cap pocket mouth.
- **Button 1.0 mm proud** of the rim (was 0.5).
Checked: no overlaps at rest or pressed; dish edge 3.5 mm from the cap edge; cap wall around the
stem pocket 1.6 mm.
