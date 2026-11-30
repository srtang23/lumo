# TriSpray S — looks-like silhouette

Outer shape only (one solid), based on the plan outline of `TriSprayWorksLikeS.py`
(soft triangle W56, R22 corners, 1.5 mm crown, nozzle corner toward +X), with:

- **Wide base, curved sides** — widest at the bottom (56 mm) and curving in to
  44.8 mm at the top (52.6 mm at mid-height); the curve stays full low down.
- **Slightly slanted top** — rises 6 mm toward the nozzle corner; highest point 200 mm.
- R4 top edge, R3 bottom edge.

| File | Use |
|---|---|
| `TriSpraySilhouette.py` | Fusion 360 script (run on a new, empty design). Also runs as plain Python (numpy + scipy) to export the STL. |
| `TriSpraySilhouette.stl` | Mesh export of the same geometry (one R3.5 rounding on both edges). |
| `preview.png` | Side / front / 3/4 / top render |

Tune `WIDTH` (base), `SCALE_TOP`, `CURVE` (curvature) and `TOP_DROP` (slant) at the top of the script.

Nozzle: 6 × 4 mm R1.5 rounded-rectangle recess, 3 mm deep, on the +X corner at z 176.15
(`NOZZLE_*`). The STL export subtracts it with `manifold3d` (`pip install manifold3d`).
`BELLY` adds an outward bulge at mid-height (fraction of base width).
