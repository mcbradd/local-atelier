# Salt Circuit · Local Atelier

**[Watch the reel and inspect the assets](https://mcbradd.github.io/local-atelier/)**

A pilot, a survey robot and a rally across a dry lake. This is Bradd McBrearty’s collection of local AI and technical art experiments, developed with Codex. The same workstation generated the frames, reconstructed the robot, rendered its turntable, simulated the impact and produced the soundtrack.

![Pilot on the flats](site/assets/plates/pilot.webp)

The four [widescreen studies](docs/production.md#widescreen-shot-studies) pair a new motion test with a related original take. Each includes the starting image, an editable graph and the seed. The film viewer also opens the rear pursuit shot.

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

## Agent use

Run `./scripts/register.ps1` to opt in to workstation-wide discovery. This creates the launcher under `bin`, installs the [local-atelier skill](agents/local-atelier/SKILL.md) in existing Codex, Claude and Gemini profiles, and appends a marked paragraph to their instruction files once. The launcher calls the original checkout, so keep it in place. The setup script alone leaves agent profiles untouched.

## Rebuild and publish

The frontend is static with self-hosted fonts, video, sound, downloadable models and a lazy Three.js viewer. The built files are checked in. Node 24 and FFmpeg are needed to rebuild the viewer bundle and audio peaks.

```powershell
npm ci
npm run build
py -3.14 scripts/check.py
# Serve site/ on 127.0.0.1:4175, then run the Chrome tests
node scripts/test.mjs http://127.0.0.1:4175/
```

Pushing main runs the [Pages workflow](.github/workflows/pages.yml), checks the public files and publishes only `site/` with a revision marker. Confirm the live deployment with `python scripts/verify_live.py` and `node scripts/test.mjs https://mcbradd.github.io/local-atelier/`. No browser session can submit jobs to the workstation through this site.
