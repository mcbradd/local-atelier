# Salt Circuit opening shots

The station uses frame 16 to fit two parabolic receivers, their mounts, the tower facades, dunes and tidal bar. A physical reflection camera renders the salt pool. Forward/backward optical tracking estimates the camera motion and the red figure's joint positions. The dust fields evolve in world space.

The pilot uses a locally generated Pixal helmet from an isolated crop of released frame 84, a remeshed open shell, its interior, a curved visor, an anatomically fitted head and a continuous pressure coif. The eye surfaces have a separate cornea, iris, upper lid and lower lid. Frame 123 supplies lid material in its closed configuration. The rigid helmet and moving suit use separate fits. The pilot's generic facial topology is derived from [MediaPipe's Apache-licensed canonical face model](https://github.com/google-ai-edge/mediapipe/blob/a908d668c730da128dfa8d9f6bd25d519d006692/mediapipe/modules/face_geometry/data/canonical_face_model.obj). Distribution copies of the license and modification notice accompany the pilot data.

## Rebuild

Run from the repository root with NumPy, SciPy, Pillow, Numba and OpenCV available. Set WORK to a private scratch folder and TRACKING to the root containing the evaluator-released salt-circuit directory. Place the locally fitted donor in WORK/helmet.glb, or supply the local Atelier interpreter with --atelier-python after reserving its GPU lane. The build downloads the pinned generic face model once and verifies its SHA-256.

```powershell
python scripts/reconstruct/station/build.py --work $env:WORK --tracking $env:TRACKING
node scripts/reconstruct/station/preview.mjs $env:WORK '16,84,123' '0,-55:17,55:17' '0,1'
node scripts/reconstruct/station/integration.mjs $env:WORK
```

The direct-view RGB diagnostic measures full-frame and fixed feature rectangles at 1280 × 720. It reads only released frame indices. The integrated check renders all six actual modules, exercises their custom render hooks, checks renderer state, and compares sampled pixels after seeks. The independent six-category evaluation has separate references and acceptance criteria.
