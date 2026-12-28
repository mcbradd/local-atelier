"""Private inference for released calibration frames. Run with Atelier's CUDA Python."""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
import torch
from transformers import AutoImageProcessor, AutoModelForDepthEstimation, SamModel, SamProcessor

os.environ["HF_HUB_OFFLINE"] = "1"
from paths import CACHE, observations
DEPTH = "depth-anything/Depth-Anything-V2-Small-hf"
SAM = "Zigeng/SlimSAM-uniform-77"


def fit(slug, config, only, secondary=False):
    files = observations(slug)
    released = set(files)
    cache = CACHE / slug
    cache.mkdir(exist_ok=True, parents=True)
    depth_processor = AutoImageProcessor.from_pretrained(DEPTH, local_files_only=True)
    depth_model = AutoModelForDepthEstimation.from_pretrained(DEPTH, local_files_only=True).cuda().eval()
    segmenter = SamModel.from_pretrained(SAM, local_files_only=True).cuda().eval()
    processor = SamProcessor.from_pretrained(SAM, local_files_only=True)
    with torch.inference_mode():
        for shot in config:
            if only is not None and shot["key"] != only:
                continue
            prompts={}
            prompt_path=cache/f'{shot["key"]:04}-prompts.json'
            if secondary and prompt_path.exists():
                prompts=json.loads(prompt_path.read_text())
            for i in sorted(released.intersection(range(shot["start"], shot["end"]))):
                if i in shot.get("exclude", []) or i < 3 or (i > 235 and shot["end"] == 240):
                    continue
                im = Image.open(files[i]).convert("RGB")
                dest = cache / f"{i:04}-depth.npy"
                if not dest.exists():
                    inputs = depth_processor(images=im, return_tensors="pt").to("cuda")
                    estimate = depth_model(**inputs).predicted_depth
                    depth = torch.nn.functional.interpolate(estimate[:, None], size=(im.height, im.width),
                                                           mode="bicubic", align_corners=False)[0, 0]
                    np.save(dest, depth.float().cpu().numpy().astype("float16"))
                arm=shot.get("arm",{})
                additional=arm.get("frame")==i and not (cache/f"{i:04}-arm.npy").exists()
                if not additional and (i != shot["key"] and str(i) not in prompts):
                    continue
                if not additional and (cache / f"{i:04}-masks.npz").exists():
                    continue
                pix = processor(images=im, return_tensors="pt").to("cuda")
                features = segmenter.get_image_embeddings(pix.pixel_values)
                masks = {}
                for part in ([["far-arm",arm["box"],arm["points"]]] if additional else prompts.get(str(i), shot["parts"])):
                    name, box = part[:2]
                    inputs = processor(images=im, input_boxes=[[box]], return_tensors="pt").to("cuda")
                    params = dict(image_embeddings=features, input_boxes=inputs.input_boxes)
                    if len(part) > 2:
                        points = part[2]
                        inputs = processor(images=im, input_points=[[[p[:2] for p in points]]],
                                           input_labels=[[[p[2] for p in points]]], return_tensors="pt").to("cuda")
                        params.update(input_points=inputs.input_points, input_labels=inputs.input_labels)
                    output = segmenter(**params)
                    result = processor.image_processor.post_process_masks(
                        output.pred_masks.cpu(), pix.original_sizes, pix.reshaped_input_sizes
                    )[0][0].numpy()
                    choice = int(output.iou_scores[0, 0].argmax())
                    masks[name] = result[choice]
                if additional:
                    np.save(cache/f"{i:04}-arm.npy",masks["far-arm"])
                else:
                    np.savez_compressed(cache / f"{i:04}-masks.npz", **masks)
                print(slug, i, {k: int(v.sum()) for k,v in masks.items()}, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("slug")
    p.add_argument("--key", type=int)
    p.add_argument("--secondary", action="store_true")
    args = p.parse_args()
    fit(args.slug, json.loads((Path(__file__).parent / f"{args.slug}.json").read_text()), args.key, args.secondary)


