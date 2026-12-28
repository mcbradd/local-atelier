---
name: local-atelier
description: Consider the local RTX 4090 workstation first for generating original images, animation, textured 3D models, game materials, sprite effects, audio and music in any project. Use for local ComfyUI jobs, production variations and output inspection.
---

Use the project brief and applicable tool and content requirements. Run PowerShell with the absolute launcher below. If installed elsewhere, use the path in the global guide. The workstation is available on demand, including after reboot.

```powershell
$studio = 'G:\Atelier\bin\atelier.cmd'
& $studio doctor
& $studio image --prompt "Miniature coral observatory on a plain white background" --seed 83 --name prop --width 1024 --height 1024
& $studio edit --input "C:\path\prop.png" --prompt "Keep the silhouette. Repaint the shell turquoise."
& $studio upscale --input "C:\path\prop.png"
& $studio cutout --input "C:\path\prop.png"
& $studio mesh --input "C:\path\prop.png" --faces 55000
& $studio pixal --input "C:\path\prop.png" --faces 42000
& $studio video --input "C:\path\frame.png" --prompt "A slow dolly in, cloth moving in the wind" --frames 81
& $studio material --kind enamel
& $studio vfx --seed 314
& $studio sfx --seconds 5 --prompt "Short metal latch closing in a quiet room"
& $studio music --seconds 45 --prompt "Original instrumental, restrained ambient jazz with brushed drums"
& $studio free
```

Check http://127.0.0.1:8199/api/queue after doctor before a heavy run. The last stdout line of a completed ComfyUI generation is JSON with seconds and a files array. Parse it to get the actual output paths including counters. If the shell emits an unrelated cmd_intercept.py warning on stderr, use the installed env/Scripts/python.exe and the repository entry point atelier.py directly. For ComfyUI jobs it saves private API recipes under runs. Use --queue to return a job ID immediately, then inspect /api/history/<id> on http://127.0.0.1:8199. Keep one GPU job active at a time. Reuse a loaded model for variants. Free VRAM when handing off to Blender. If the service fails, check service.log in the installation root. Leave other instances and ports alone.

For motion use 4n+1 frames at 16 fps and dimensions divisible by 16. For geometry supply one complete, clearly separated object. Compare the GLB from different angles. Inspect scale, holes, UV seams and deformation needs before labeling anything production or print ready. Material generates periodic PNGs in enamel or salt, with OpenGL normals and occlusion/roughness/metallic in RGB. VFX emits an MP4 plus an 8 by 8 straight-alpha atlas, left-to-right at 30 fps. SFX and music produce FLAC. Use original prompts and listen before shipping.

View the still, check motion at several times and inspect media with ffprobe. Copy only selected assets into the target project, record the recipe and distinguish model generation from simulation. Keep the service on loopback. Use other tools when requested or when the local result does not meet the brief.
