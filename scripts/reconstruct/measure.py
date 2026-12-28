"""Diagnostic RGB-only distances from the released calibration clock."""
import argparse
import json
import numpy as np
from PIL import Image
from paths import CACHE,observations


def measure(slug):
    root=CACHE/slug
    measurements=[]
    for k,file in sorted(observations(slug).items()):
        target=root/"preview"/f"{k}-0.png"
        if not target.is_file():continue
        ref=np.asarray(Image.open(file).convert("RGB"),dtype=float)
        beauty=np.asarray(Image.open(target).convert("RGB"),dtype=float)
        # The standalone capture isolates the scene from the host's display-code fade.
        gain=min(1,k/5,(240-k)/14)
        error=np.abs(ref-np.rint(beauty*gain)).mean(axis=2)/2.55
        measurements.append({"frame":k,"region":"frame","meanPercent":round(float(error.mean()),5)})
        masks=root/f"{k:04}-masks.npz"
        if masks.exists():
            for name,mask in np.load(masks).items():
                if mask.any():
                    measurements.append({"frame":k,"region":name,"meanPercent":round(float(error[mask].mean()),5)})
    def summarize(rows):
        values=[r["meanPercent"] for r in rows]
        worst=max(rows,key=lambda r:r["meanPercent"])
        return dict(n=len(rows),median=float(np.median(values)),p95=float(np.percentile(values,95)),
                    maximum=worst,atOrAboveFive=sum(v>=5 for v in values))
    report={"slug":slug,"metric":"uncertified released-calibration mean absolute display-code RGB / 255, percent",
            "image":summarize([r for r in measurements if r["region"]=="frame"]),
            "regions":summarize([r for r in measurements if r["region"]!="frame"]),
            "measurements":measurements}
    (root/"calibration-rgb.json").write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!="measurements"}))


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("slug");args=parser.parse_args()
    measure(args.slug)
