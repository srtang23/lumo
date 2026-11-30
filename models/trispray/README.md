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
