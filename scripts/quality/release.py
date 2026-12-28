"""Read-only release evidence checker. Returns 2 for gaps and 1 for a measured failure."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

from compare import FILMS, LIMIT, read, require, sha


def evidence(root, item):
    path=(root/item["file"]).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(),"Missing evidence file")
    require(sha(path)==item["sha256"],"Evidence digest mismatch for "+str(path))
    return path


def report_measurement(item):
    # The observer must supply independently derived reference and candidate quantities.
    # Positions are in the same native pixel space, timing uses the fixed event interval.
    ref=item["source"]; got=item["candidate"]; scale=item["scale"]
    require(isinstance(ref,list) and len(ref)>0 and isinstance(got,list) and len(ref)==len(got),
            "Missing corresponding observation")
    require(all(isinstance(v,(int,float)) and math.isfinite(v) for v in [*ref,*got,scale]) and scale>0,
            "Invalid observation scale or values")
    require(item["units"] and item["scaleBasis"] and item["id"] and item["sourceVisibility"]=="visible","Incomplete measurement")
    return math.dist(ref,got)/scale*100


def releases(index):
    manifest=read(index)
    root=index.parent
    revision=manifest.get("revision","")
    require(re.fullmatch(r"[a-f0-9]{40}",revision),"Missing exact git revision")
    site=manifest["site"].rstrip("/")+"/"
    require(urlparse(site).scheme=="https","Acceptance needs the published HTTPS site")
    require(set(manifest["films"])==set(FILMS),"Missing film(s)")
    publish=read(evidence(root,manifest["publication"]))
    require(publish["site"]==site and publish["revision"]==revision and publish["byteIdentical"] is True
            and publish["assets"] and len(publish["assets"])==publish["assetsVerified"],"Missing verified live asset inventory")
    failures=[];gaps=[];total=0
    overrides={}
    for record in manifest.get("resolutions",[]):
        path=evidence(root,record)
        r=read(path)
        require(r["reviewer"] and r["revision"]==revision and r["basis"] and r["measurementId"],"Incomplete manual resolution")
        if r["sourceStatus"]=="visible":
            measured=report_measurement(r["directMeasurement"])
            evidence(root,r["directMeasurement"]["evidence"])
            require(measured<LIMIT,"Direct measurement for failed detector exceeds tolerance")
        else:
            require(r["sourceStatus"] in ("invisible","indeterminate") and r["frozenVisibilitySha256"]==manifest["contractSha256"],
                    "Expected feature cannot be waived")
            evidence(root,r["sourceEvidence"])
        key=(r["film"],r["split"],r["index"],r["measurementId"],r["reason"])
        require(key not in overrides,"Duplicate resolution")
        overrides[key]=r
    for slug,(width,height,count,fps) in FILMS.items():
        bundle=manifest["films"][slug]
        for split in ("all","calibration","holdout"):
            report=read(evidence(root,bundle[split]))
            require((report["selection"],report["film"],report["revision"])==(split,slug,revision),"Wrong split, film or revision")
            require(report["contractSha256"]==manifest["contractSha256"],"Changed measurement contract")
            require(report["shot"] is None and report["frames"]>0,"Partial film evidence")
            if split=="all":
                require(report["frames"]==count,"Missing presentation frames")
                total+=report["frames"]
            require(report["observations"],"Empty measurements")
            for r in report["observations"]:
                d,s=r["delta"],r["scale"]
                if d is None:
                    key=(slug,split,r["frame"],r["name"],r["reason"])
                    if key not in overrides:gaps.append(key)
                else:
                    require(math.isfinite(d) and math.isfinite(s) and d>=0 and s>0,"Invalid numeric comparison")
                    if 100*d/s>=LIMIT:failures.append((slug,split,r["frame"],r["name"],100*d/s))
            # An external independent observation can resolve a failed detector, but its
            # region must be traced and reconciled before release, never silently skipped.
            for item in report["excluded"]:
                if item["reason"]=="event window not continuously sampled" and split!="all":
                    continue
                key=(slug,split,item.get("frame",item.get("shot")),item["region"],item["reason"])
                if key not in overrides:gaps.append(key)
            capture=read(evidence(root,bundle[split+"Capture"]))
            require(capture["page"]==site+slug+"/" and capture["revision"]==revision and capture["complete"] is True,
                    "Captured another route/revision")
            require(bundle[split+"Capture"]["sha256"]==report["captureSha256"],"Wrong capture joined to grade")
            for url,digest in capture["assets"].items():
                require(url.startswith(site) and publish["assets"].get(url[len(site):].split("?")[0])==digest,
                        "Captured runtime differs from published asset inventory")
        audio=read(evidence(root,bundle["audio"]))
        require(audio["site"].rstrip("/")+"/"==site,"Audio captured another site")
        films=[film for film in audio["films"] if film["film"]==slug]
        require(len(films)==1,"Missing or duplicate audio result")
        actual=films[0]; samples=891840 if slug=="salt-circuit" else 720000
        require(actual["sampleRate"]==48000 and actual["channels"]==2 and actual["samplesPerChannel"]==samples
                and actual["pcmIdentical"] is True,"Incorrect PCM format or samples")
        require(actual["observations"] and actual["cues"] and actual["transport"],"Missing browser audio or transport evidence")
        if not actual["passed"]:failures.append((slug,"browser audio/transport"))
        for cue in actual["cues"]:
            delay=cue["maxOffset"]; seconds=cue["interval"]
            if delay is None:
                gaps.append((slug,"sound",cue["id"],"unobserved cue"))
            elif not (math.isfinite(seconds) and seconds>0 and math.isfinite(delay) and 0<=delay<min(1/fps,.05*seconds)):
                failures.append((slug,"cue",cue["id"],delay))
        review=read(evidence(root,bundle["review"]))
        require(review["reviewer"] and review["reviewedAt"] and review["revision"]==revision
                and review["page"]==site+slug+"/", "Missing independent, published review")
        count_shots=6 if slug=="salt-circuit" else 3
        require(set(review["shots"])=={str(i) for i in range(count_shots)},"Missing shot reviews")
        for shot,record in review["shots"].items():
            require(record["signedBy"] and record["visibility"] and record["uncertainty"] and record["alternateAngles"],
                    "Incomplete source/alternate-view review")
            for group in ("models","effects","physics","camera control","lighting","sound"):
                measurements=record["measurements"][group]
                require(measurements,"Missing individual "+group+" measurements")
                for item in measurements:
                    evidence(root,item["evidence"])
                    error=report_measurement(item)
                    if error>=LIMIT:failures.append((slug,shot,group,item["id"],error))
            for check in ("nativeBeauty","clayAndIds","effectsIsolation","sideRearAbove","movingTransitions","transport","physicalContacts"):
                outcome=record["observed"][check]
                require(outcome["notes"] and outcome["evidence"],"Missing signed visual "+check)
                for item in outcome["evidence"]:evidence(root,item)
                if outcome["result"]!="pass":gaps.append((slug,shot,check,outcome["result"]))
    require(total==1407,"Expected all 1,407 directed frames")
    return failures,gaps


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index",type=Path)
    opts=parser.parse_args()
    try:
        failures,gaps=releases(opts.index)
        print(json.dumps({"approved":not failures and not gaps,"failed":len(failures),"unverified":len(gaps),
                          "firstFindings":(failures+gaps)[:12]},indent=2))
        sys.exit(1 if failures else 2 if gaps else 0)
    except (ValueError,KeyError,TypeError,IndexError,OSError) as err:
        print("INCOMPLETE:",err,file=sys.stderr)
        sys.exit(2)
