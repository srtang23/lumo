# TriSpray S — looks-like silhouette

Outer shape only (one solid), based on the plan outline of `TriSprayWorksLikeS.py`
(soft triangle W56, R22 corners, 1.5 mm crown, nozzle corner toward +X), with:

- **Curved sides** — the outline is scaled along a smooth barrel curve:
  53.2 mm wide at the base, 56 mm at z = 75 (fullest), 48.2 mm at the top.
- **Slightly slanted top** — rises 6 mm toward the nozzle corner; highest point 200 mm.
- R4 top edge, R3 bottom edge.

| File | Use |
|---|---|
| `TriSpraySilhouette.py` | Fusion 360 script (run on a new, empty design). Also runs as plain Python (numpy + scipy) to export the STL. |
| `TriSpraySilhouette.stl` | Mesh export of the same geometry (one R3.5 rounding on both edges). |
| `preview.png` | Side / front / 3/4 / top render |

Tune `SCALE_BASE`, `SCALE_TOP`, `Z_FULL` (curvature) and `TOP_DROP` (slant) at the top of the script.
