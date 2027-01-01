# Local Atelier

**[Watch five films](https://mcbradd.github.io/local-atelier/)** · [Browse the workflow library](https://mcbradd.github.io/local-atelier/#workflows) · [Set up a workstation](https://mcbradd.github.io/local-atelier/#setup)

Bradd McBrearty’s local AI and technical art portfolio, made with Codex assistance. A single RTX 4090 workstation produced the imagery, video, geometry, materials, effects and sound. Each project opens with a finished film and lets you inspect the decisions behind it.

[![A miniature courier carries a strawberry along a log](films/forest-delivery/01.webp)](https://mcbradd.github.io/local-atelier/forest-delivery/)

| Film | What to look for | Project |
| --- | --- | --- |
| [Forest Delivery](https://mcbradd.github.io/local-atelier/forest-delivery/) | One tiny courier, a downpour and a shared meal. Compare the sweater and berry through three changes of light. | [Edit kit](https://mcbradd.github.io/local-atelier/forest-delivery/forest-delivery.zip) |
| [Last Orders](https://mcbradd.github.io/local-atelier/last-orders/) | A kitten calls across the water. Listen for the first meow before the rain shot. | [Edit kit](https://mcbradd.github.io/local-atelier/last-orders/last-orders.zip) |
| [Contour](https://mcbradd.github.io/local-atelier/contour/) | A jewelry study turns into a family memory through a hand and an old photograph. | [Edit kit](https://mcbradd.github.io/local-atelier/contour/contour.zip) |
| [Still Water](https://mcbradd.github.io/local-atelier/still-water/) | A departure in woodcut. Watch the heron leave the boat behind. | [Edit kit](https://mcbradd.github.io/local-atelier/still-water/still-water.zip) |
| [Salt Circuit](https://mcbradd.github.io/local-atelier/salt-circuit/) | A sci-fi rally with alternate takes, two textured models, relightable surfaces and a particle simulation. | [Shot recipes](docs/production.md#widescreen-shot-studies) |

## Recut a film on a CPU

Extract one edit kit and open a terminal inside it. Use Python 3.10+ and FFmpeg with libx264 on PATH. These commands reproduce the cut, then swap the last two shots. They leave the sources intact.

```sh
python rebuild.py
python rebuild.py --replace 2 03.mp4 --replace 3 02.mp4 --out alternate.mp4
```

From a checkout, run `python scripts/rebuild.py films/contour`. Read the [film guide](docs/production.md#three-shot-films) to change timing, rework a score or generate a replacement with a compatible local ComfyUI server. Every kit includes eight API graphs with example prompts. No account or neural model is needed to re-edit the supplied footage.

## Try it locally

The reference machine runs Windows, one RTX 4090 with 24 GB of VRAM, 64 GB of RAM, two NVMe model locations, PowerShell 7, Git, uv, FFmpeg and Blender 5.2. The full pinned model set is 118.5 GB before reuse. Allow room for the environment, uv cache and renders. Upstream models retain their own terms. Review the [model sources](scripts/models.json) before downloading.

```powershell
git clone https://github.com/mcbradd/local-atelier.git
Set-Location local-atelier
./scripts/setup.ps1 -Root G:\Atelier -Library E:\AI\models
$python = 'G:\Atelier\env\Scripts\python.exe'
& $python atelier.py doctor
& $python atelier.py image --prompt "Small ceramic submarine on white" --seed 183 --width 1024 --height 1024
```

Change the two paths to suit the workstation. Set `ATELIER_HOME` and `ATELIER_LIBRARY` for direct Python calls with custom paths. Paths are carried automatically by the optional agent launcher. For the environment alone, run setup with `-SkipModels`. The installer pins ComfyUI to v0.50.0, installs the Windows CUDA environment, verifies existing shared weights against SHA-256 and downloads missing assets from revision-specific URLs. A different existing file in the installation directory stops the download instead of overwriting it.

Open [local ComfyUI](http://127.0.0.1:8199/) to inspect the queue. It uses loopback, offline mode, core nodes, PyTorch attention, dynamic VRAM management, NVMe offload and 2 GB of VRAM headroom. The CLI starts it on demand. A local prompt may contain sensitive work. Keep the service private.

## Make an asset

Use `atelier.py` with a task from this table. Every neural workflow has a corresponding [API graph](workflows). Supply your own text and stage your own input images. Graphs retain public production settings, with private text replaced by placeholders.

| Task | Input and result |
| --- | --- |
| `image` | A prompt to Z-Image Turbo. Set dimensions in multiples of 16. |
| `edit` | An image and instruction to Qwen Image Edit 2511 with a four-step Lightning adapter. |
| `upscale`, `cutout` | An image to 4× Real-ESRGAN or a transparent BiRefNet PNG. |
| `video` | A first frame and camera or action prompt to two-stage Wan 2.2. Defaults to 81 frames at 16 fps. |
| `mesh`, `pixal` | One isolated subject to a textured GLB with TRELLIS.2 or Pixal3D. Adjust the target triangle count with `--faces`. |
| `material` | A seed and `--kind enamel` or `--kind salt`. Writes base color, OpenGL normal, packed occlusion/roughness/metallic and height maps. |
| `vfx` | A seed to an MP4 and straight-alpha 8×8 particle atlas. |
| `music`, `sfx` | A prompt and `--seconds` to an original instrumental or an isolated effect. The result is FLAC. |
| `free` | Request a GPU unload when the queue is idle. |

```powershell
& $python atelier.py mesh --input .\site\media\crab.webp --faces 55000
& $python atelier.py video --input .\site\media\rover.webp --prompt "Low tracking shot, wheels spinning, dust blowing back"
& $python atelier.py material --kind salt
& $python atelier.py vfx --seed 347
& $python atelier.py music --seconds 45 --prompt "Original instrumental with sparse drum accents and low strings"
```

For queued neural jobs, `--queue` returns an ID. For a blocking run, the last stdout line is JSON with elapsed seconds and output paths. Inputs, run records and outputs stay under the installation root. Sampling, GPU kernels and checkpoint revisions can change the result for a fixed seed. [Production notes](docs/production.md) explain what was measured.

## GPU memory between jobs

The workstation launcher starts a hidden listener with the server. It waits for five seconds of idle time, checks the latest terminal job and verifies that both queues are empty before requesting model unload and cache cleanup. Queue related prompts together to reuse warm models. A later job may pay the model load cost again. The listener exits with the server. Check `idle-release.log` in the installation directory for requests. The manual `free` command remains available.

## Agent use

Run `./scripts/register.ps1` to opt in to workstation-wide discovery. This creates the launcher under `bin`, installs the [local-atelier skill](agents/local-atelier/SKILL.md) in existing Codex, Claude and Gemini profiles, and appends a marked paragraph to their instruction files once. The launcher calls the original checkout, so keep it in place. The setup script alone leaves agent profiles untouched.

## Review a revision from any project

Read the [portable agent guide](https://mcbradd.github.io/local-atelier/local-atelier.md) or use `atelier.cmd guide` on the workstation. For the portable examples set `ATELIER_HOME` to the installation folder first. A chat without local tool access can read the guide but cannot start the workstation. Keep private inputs and reports out of shared folders. The [research ledger](docs/production-research.md) links each technique to a small trial.

Use `changes` to catch an unexpected graph change, `review` for paired short takes and silent proxies, `layers` for RGBA array textures, and `player` for Chrome playback and touch checks. Each command accepts `--help`. The offline media tests use PyAV, NumPy and Pillow from the installed environment plus FFmpeg on PATH. Run `python scripts/test_take_review.py` there. To check an extracted texture use `node scripts/test-layers.mjs PATH_TO_LAYER_FOLDER` after npm ci.

For seek testing, serve a public-only staging tree with HTTP byte ranges. The basic Python server below can return 200 instead of 206 and limit seeks to the beginning. Confirm the browser's seekable interval in the player report. The static portfolio suites below can still run on the basic server.

## Tool trials

[Compare the workstation results](https://mcbradd.github.io/local-atelier/lab/). The lab loads saved test measurements and renders the comparisons locally in the browser. It needs no model downloads. The [robot test](https://mcbradd.github.io/local-atelier/lab/#benchmark) compares six single-subject renders to matching alpha passes. To regenerate the inputs and RGBA references from the survey model, run `node scripts/render-mask-control.cjs .local/controls`. The published masks are saved inference outputs. The frame checks in the browser suite use FFmpeg on the published inputs.

## Rebuild and publish

Use Python 3.10+ from the repository root. The static generator assembles the portfolio and downloads in `dist/`. For Chrome tests install Node 24 and run `npm ci`. The optional `npm run build` refreshes the Salt Circuit viewer and waveforms with FFmpeg. The checked-in viewer is ready to serve.

```powershell
python -m unittest scripts.test_idle_release
python scripts/check.py
python scripts/test_kits.py
python -m http.server 4175 --bind 127.0.0.1 --directory dist
```

In another terminal, run all three browser suites. The kit tests require FFmpeg and ffprobe.

```powershell
node scripts/test-portfolio.mjs http://127.0.0.1:4175/
node scripts/test-lab.mjs http://127.0.0.1:4175/lab/
node scripts/test.mjs http://127.0.0.1:4175/salt-circuit/
```

Pushing main runs the [Pages workflow](.github/workflows/pages.yml), checks the generated project and publishes `dist/` with a revision marker. Verify the release with `python scripts/verify_live.py` and repeat all three browser tests against the Pages URLs. The site is static. All generation commands run on the visitor’s machine.
