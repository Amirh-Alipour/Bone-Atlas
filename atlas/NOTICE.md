# BodyParts3D attribution

BodyParts3D, © The Database Center for Life Science licensed under [CC Attribution-Share Alike 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/).

The eight converted meshes, their derived geometry, visualizations and embedded atlas data are provided under those same terms. Preserve attribution, identify changes and share adapted atlas content under the same license. This statement concerns the atlas and its derivatives. Separate OpenSim inputs used in the original rigid study are documented in [the rigid protocol](../docs/protocol.md).

[BodyParts3D version 3.0 via Kevin Mattheus Moerman](https://github.com/Kevin-Mattheus-Moerman/BodyParts3D/tree/2c83c698788cff57f6317bddcf712e7acfbea7d8). The intermediary converted OBJ to STL. Here identical vertices were merged and indexed triangles saved as compressed NumPy archives without changing the model coordinates. Derived displays apply colors, orthographic projection, synthetic poses and geometric probe overlays. The surface units are interpreted as millimeters.

| Bone | Right | Left |
|---|---|---|
| Femur | FMA24474 | FMA24475 |
| Tibia | FMA24477 | FMA24478 |
| Fibula | FMA24480 | FMA24481 |
| Patella | FMA24486 | FMA24487 |

The [manifest](sources.json) records original STL digests. To retrieve and compare all upstream files, use a new directory and run `python restore_atlas.py --out local/atlas-check` from the repository root. Add `--local folder` for pre-downloaded originals. The repository already contains the converted geometry.
