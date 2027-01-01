# Local Atelier development moved

**[Open the official Local Atelier repository](https://github.com/mcbradd/local-atelier-tools)** for setup, changes, issues and pull requests. [Command library and current agent guide](https://mcbradd.github.io/local-atelier-tools/).

This is a read-only film and research archive. Do not develop, install or register tooling here. On the original workstation open `C:\Projects\Local-Atelier` and read its AGENTS.md. Elsewhere clone `https://github.com/mcbradd/local-atelier-tools.git` into a separate directory. Preserve any local work.

## Film archive


**[Watch five films](https://mcbradd.github.io/local-atelier/)** · [Browse the workflow library](https://mcbradd.github.io/local-atelier/#workflows) · [Set up a workstation](https://github.com/mcbradd/local-atelier-tools#installation)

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

## Tool trials

[Compare the workstation results](https://mcbradd.github.io/local-atelier/lab/). The lab loads saved test measurements and renders the comparisons locally in the browser. It needs no model downloads. The [robot test](https://mcbradd.github.io/local-atelier/lab/#benchmark) compares six single-subject renders to matching alpha passes. To regenerate the inputs and RGBA references from the survey model, run `node scripts/render-mask-control.cjs .local/controls`. The published masks are saved inference outputs. The frame checks in the browser suite use FFmpeg on the published inputs.
