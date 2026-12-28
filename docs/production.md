# Production notes

## Creative tests

| Experiment | What to inspect |
| --- | --- |
| Portrait to motion | The navigator blinks behind the curved visor. The frame is a locally generated fictional subject. |
| Rally coverage | A low tracking shot and a rear pursuit shot put the viewer on opposite sides of the truck. Inspect the dust and wheel motion at full speed. |
| Environment | The painted relay station keeps a small figure for scale. Some background movement is intentionally subtle. |
| Mesh reconstruction | Compare two inferences of the unobserved back. The 41,998-triangle Pixal3D and 55,000-triangle TRELLIS.2 studies have 2K surface textures. They are static concepts without a production rig, collision, print certification or animation retopology. |
| Surface response | Relight the 1K web previews. The local generator makes 2K maps. The normal and roughness follow the same seams, cracks and wear as the color. |
| Impact | A fixed-step simulation combines perspective projection, gravity, drag, bounce, a ring and emissive trails. The 64-frame sheet covers the central burst, with the tail extending in the three-second movie. |
| Score and effects | Listen to the instrumental and isolated engine, pincer clicks and wind. The film mixes sections from those four recordings. |
| Style range | A miniature courier, floating restaurant, ring and print test tactile, isometric, product and graphic direction. |

## Widescreen shot studies

The opening artwork and the four shot cards grew out of a local Z-Image Turbo mockup. Qwen Image Edit 2511 generated clean artwork from references for each region. Real-ESRGAN enlarged the pilot portrait before the final 2592 × 1120 export. HTML draws the title and controls separately. The hero is a poster for the film.

Open a card to see its motion test. The second playback button switches to a related shot from the original collection. The running figure and the many-legged robot are concept studies. Inspect foot contact and leg continuity before using these takes in a final sequence.

| Input | Motion workflow | Seed | Related shot |
| --- | --- | ---: | --- |
| [The navigator](../site/assets/plates/navigator.png) | [Helmet turn](../workflows/rush-navigator.json) | 122 | Visor study |
| [Dust trail](../site/assets/plates/rover.png) | [Dune run](../workflows/rush-rover.json) | 445 | Low tracking shot |
| [Field scout](../site/assets/plates/scout.png) | [Mechanical walk](../workflows/rush-scout.json) | 596 | Blender turntable of a different scout design |
| [The sprint](../site/assets/plates/station.png) | [Profile run](../workflows/rush-station.json) | 980 | Relay station |

The four additional Wan 2.2 shots each use 65 frames at 1008 × 432 and 16 fps. In ComfyUI, stage the matching PNG in the input folder and supply a motion prompt. An example for the local CLI follows.

```powershell
& $python atelier.py video --input .\site\assets\plates\rover.png --seed 445 --width 1008 --height 432 --frames 65 --prompt "Track the truck across the dunes as the tires kick up a stream of sand."
```

## Workstation choices

The system uses the native model paths in [ComfyUI v0.50.0](https://github.com/Comfy-Org/ComfyUI/tree/v0.50.0) and the Windows CUDA 13.0 wheels for PyTorch 2.9.1. The clean runtime is independent of existing portable builds and third-party node packs. Model loaders search the dedicated directory before the shared library. New weights stay on NVMe. Model metadata, exact paths and file hashes are in the [manifest](../scripts/models.json).

Z-Image Turbo was sampled in nine steps. Wan used separate FP8 high- and low-noise experts with matching four-step adapters at 960 × 544. The two geometry passes used native int8 weights, background separation, shape and texture sampling, remeshing, simplification, UV layout and texture baking. The turntable is a Blender Cycles render. The browser uses the same GLBs with independent studio lighting.

A first run used an existing mixed-precision Qwen text encoder for the stills and pre-existing Wan exports for the pilot, tracking and station shots. The final installation selects the manifest-verified Qwen encoder and Wan files. The rear pursuit shot tests the new Wan set. Use these graphs as reproducible production methods. Different weights and private prompt substitutions change the resulting pixels.

## First-session observations

On this workstation the first portrait took 54 seconds including model load. The next four images each took 5–7 seconds. The two geometry jobs took 47 and 48 seconds. The 45-second ACE-Step instrumental took 21 seconds. Four 81-frame shots returned in 72–110 seconds each including any queue wait. This is an observed session, with changing GPU load and caching. It is not a throughput guarantee.

## Sources and release boundaries

The public [ComfyUI workflows](https://github.com/Comfy-Org/workflow_templates), [PixelArtistry native 3D walkthrough](https://www.youtube.com/watch?v=o7VJnIN31Ds) and [Mickmumpitz Blender workflow](https://www.youtube.com/watch?v=7J7hi-Hxpac) informed the comparison of native reconstruction and external rendering. [ACE-Step](https://huggingface.co/Comfy-Org/ACE-Step-1.5) and [Stable Audio](https://huggingface.co/Comfy-Org/stable-audio-3) have separate jobs for music and effects. See each upstream model card for terms. The published project contains no vendor model weights, private correspondence, source archive, purchased workflow packs or user history.

The portfolio and tooling were made with Codex assistance. The scripts in this repository generate the procedural material and effect assets. The neural studies are AI outputs. The exported media is curated separately from the private render directory. The packaging and reel scripts expect those selected session filenames, so adjust the input list for a new production.
