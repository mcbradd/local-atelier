# Validating the five directed films

The acceptance target is **less than 5% for each required observation** in models, effects, sound, physics, camera control and lighting. The player must also survive inspection from a new angle and look convincing throughout the cut on the published page. This document defines measurements. No candidate has been certified by this contract.

## Reference and clock

Use the original published film encodes. The master for each short is `films/<slug>/film.mp4`. Salt Circuit uses `site/media/reel.mp4`. Takes, renders, posters and alternate studies have different timing or appearance. The private reference record contains source digests, edit ancestry, visibility and annotations. Start at repository root.

| Film | Native RGB dimensions | Rate | Picture frames | First frame of each shot | Stereo 48 kHz samples per channel |
| --- | --- | --- | --- | --- | --- |
| Forest Delivery | 912 × 608 | 16 | 240 | 0, 80, 160 | 720,000 |
| Last Orders | 912 × 608 | 16 | 240 | 0, 80, 160 | 720,000 |
| Contour | 912 × 608 | 16 | 240 | 0, 80, 160 | 720,000 |
| Still Water | 960 × 544 | 16 | 240 | 0, 80, 160 | 720,000 |
| Salt Circuit | 1280 × 720 | 24 | 447 | 0, 66, 138, 215, 253, 339 | 891,840 |

The 1,407 zero-based presentation indices include held source samples and fades. Each picture lasts a full presentation interval. Salt ends at 18.625 s, with 45 ms of picture after the 18.580 s declared audio. Keep the natural quiet tail. AAC decoding produced 720,896 and 891,904 samples/channel respectively. Discard padding beyond the declared interval. Verify source PTS, color tags, dimensions and decoded length. The masters signal limited-range BT.709 matrix/primaries and sRGB transfer. Use FFmpeg's `scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24` without a second transfer conversion. Compare source-native visible canvas pixels at the same time, aspect and framing. Use directed fades exactly as encoded.

## Holdout and custody

An independent evaluator matched the twelve archival contact sheets to takes 0, 20, 40, 60 and 80 and matched nineteen reel panels and five additional source-shot sheets. The freeze marks the edit boundaries, previously inspected angles, viewed source frames and nearby ambiguous matches as known. It groups every final frame by shot and source-frame ancestry, including repeated source samples in the 16→24 conversion. The affected regions of the archive include the discharge sheet and the robot's front/quarter/rear comparisons. Never supply source takes, the effects atlas or spin parents to fitters.

Two disjoint contiguous reserve blocks per shot are closed over source ancestry. The second block stays available for a later candidate. The sparse pack contains 125 approved views. Four sparse Salt views sit outside the denser guard convention subsequently applied to source-family neighbors. They share no reserve ancestry and are permanently classified as exposed calibration. The dense pack contains 1,099 approved indices after excluding the blocks, their two-frame neighborhood and repeated source families. Keep reserve indices, labels, raw frame captures and source digests private. The partition was frozen before release of calibration pixels. The evaluator authored and sealed source-only labels after making calibration available and before inspecting any candidate. This is the actual sequence of work.

Use separate records for calibration, the primary holdout and the full film. The full-film aggregate includes already exposed images. Open the primary reserve only after the calibration checks and signed review qualify a pinned build. If feedback from a reserve guides a change, retire it and record the exposure. Never silently promote the next full-film comparison to independent blind evidence. The reserve can establish performance only for its measured observations.

## Shot observations

Measure visible projected parts, source-defined effect envelopes, local lights, camera anchors and contacts through these edits. The private label sheet supplies native landmark pairs, sampled interiors, class masks, known occlusions, source event windows and review notes. Most scenes have no source measurement of hidden forces or of the geometry behind the visible surface. Alternate views establish construction plausibility and stability.

| Film | Shot | Features and contact evidence |
| --- | --- | --- |
| Forest Delivery | Full pack | Face, berry contour, knit, toe/bark support, pack bounce, log perspective |
| | Rain | Eye motion, sheltered face, rain direction and streak extent, fern overlap, wet log |
| | Handoff | Frog fingers, two fruit silhouettes and their union during overlap, snail and ground contact |
| Last Orders | Closing time | Roof ridge, hull, deck, foam, island corners and rigid diorama rotation |
| | Call | Orange kitten on crate, separation from boat, dock, rain angle and lantern/window glow |
| | Counter | Both cats' faces and paws, awning and stools, warm water reflections. The rescue occurs in the cut |
| Contour | Stone | Gem and bezel, gold shoulder, rock contact, green spill and beam movement |
| | Palm | Ring contact with skin, fingers crossing the bezel, final loss of stone visibility |
| | Paper | Distinct setting, position on portrait, flower overlap, portrait border, dust and warm light |
| Still Water | Lake | Heron bill, legs and waterline, boatman, reflected ink, red sun and mountaintop |
| | Lift | Opposing wing tips, leg separation at launch, ripple extent, timing of wing reversals |
| | Crossing | Flock positions and silhouettes over the red disc, low boat and lake movement. The close heron is absent |
| Salt Circuit | Station | Antennae, towers and walker, foot/water boundary, reflected figure and dust |
| | Pilot | Helmet, eye and visor outline, neck attachment, horizon, paint and face shading |
| | Robot | Pixal housing, aperture, claws, feet, floor shadow and changing occlusion during the 77-frame orbit |
| | Discharge | Column collapse, ring expansion, particle cloud, floor response, birth and decay under the 30 Hz source simulation |
| | Rover | Cab silhouette, tire outlines, tire-ground positions, dust birth and direction, background mesa |
| | Pursuit | Distant truck and ruts, separating dust trails, horizon, sunlight, final fade |

## Measurement and interpretation

- **Models.** Measure each visible outline or marked endpoint against the native annotated part span. Check both ends, internal edges and individual maximum as well as region RMS. Inspect shaded and diagnostic passes and side/rear/above views for missing backs and wrong joints.
- **Effects.** Compare position, extent, density and visible temporal evolution against the particular effect span and duration. Count a missing visible class as a failure. Compare registered source mask pixels even where candidate output has a different mask.
- **Physics.** Trace visible contact pairs, supporting surfaces, relative displacement and reversal timing. Inspect birth locations and world-space persistence for particles and trails. A projected contact can establish image agreement; its world-space support requires an independent diagnostic.
- **Camera control.** Check fixed environment and subject anchors, changes in apparent scale and separation during motion, then orbit, direct/reverse seek and reset. Screen-coordinate shifts use the relevant image axis. Part spans and angular changes use their own reference spans. Projected patch correspondence in the initial scorer uses the marked local span and is reported as such.
- **Lighting.** Record each RGB channel separately and BT.709 luma in independently fixed masks. Divide mean absolute display-code difference by 255. Also measure highlight travel and inspect reflection alignment and texture stability at speed.
- **Sound.** Compare both converted PCM channels across the complete declared interval, normalized window RMS, peaks and per-event onset and duration. Measure actual browser audio-graph output and picture submission/presentation separately. For each cue require absolute A/V error below one frame **and** below 5% of that cue's individual duration. A 10 ms detection window or a browser presentation estimate may be coarser than the target. Preserve that uncertainty. Physical speaker/display latency needs separate instrumentation where claimed.

For a vector landmark, divide Euclidean displacement by its independently fixed scale. For a traced contour, use displacement along the reference normal. Score each response before summarizing by median, p95 and maximum. Missing required render features, unreadable source measurements, ambiguous correspondence, invalid numbers and mismatched capture metadata must stay visible in the record. Review source-only ambiguities individually. Do not replace them with a score of zero. A physical or semantic category still needs direct evidence when a derivative image measurement passes.

The automated comparison extracts RGB and luma, projected landmark error, color-class extent/centroid/area and time differences between selected crossings. Sparse pyramidal optical flow propagates hand marks and rejects tracks with a forward/back consistency error of at least 0.75 px. The matching step records ambiguous peaks. A consistent optical track can still move onto the wrong object during an overlap. The initial event extractor uses a three-frame median and 20% and 80% crossings of each frozen reference movement window. Report source uncertainty of at least one presentation interval. A color threshold is a class observable. A source/candidate physical onset or a particular silhouette still needs independent confirmation.

## Run the checks

Use the project's Node/Playwright/Chrome installation, FFmpeg, FFprobe and Python with NumPy, Pillow and OpenCV. Place evidence on a volume large enough for native screenshots. Use a fresh capture directory for every run. Environment variables in the examples stand for the evaluator's private reference, calibration and capture locations.

```powershell
python scripts/quality/test_quality.py
python scripts/quality/partition.py $env:REFERENCE --check $env:CALIBRATION
python scripts/quality/partition.py $env:REFERENCE --mode dense --check $env:TRACKING
node scripts/quality/capture.mjs $env:SITE $env:CAPTURE forest-delivery $env:REVISION "$env:CALIBRATION/forest-delivery/indices.json"
python scripts/quality/compare.py forest-delivery $env:CAPTURE $env:REVISION "$env:EVIDENCE/forest.json" --private $env:REFERENCE
node scripts/test-realtime.mjs
```

For a dense selection pass its `indices.json` to both capture and `compare.py --selection`. Use `compare.py --shot 0` to restrict a run to the first shot. The capture rejects revision mismatches and stores actual served runtime digests, renderer, controls and source indices. It blocks reference video requests and screenshots the visible canvas at its native backing dimensions. Compare those response digests with the staged build and published assets. Captures of a dirty local build can carry its base revision in `revision.txt`. Use its actual asset digests and call it local calibration.

The independent evaluator can rebuild propagated reference marks with `trace_source.py` and temporal definitions with `events.py` on a **fresh private working copy** containing the frozen source labels. Keep original locks and derived manifests immutable. `partition.py --export <fresh-directory>` regenerates approved PNGs without exporting reserve views. The a priori geometry and region labels are private evaluator inputs.

For an approved, frozen candidate the evaluator captures `all` and explicitly selects `--selection holdout --open-reserve` or `--selection all --open-reserve`. These reports belong in private QA storage. The scorer exits 1 for a measured miss and 2 for invalid evidence. A zero exit on a calibration batch means its numeric checks passed. Each image report retains `acceptance: UNVERIFIED` because it measures only part of the contract.

## Acceptance record

Run `python scripts/quality/release.py <private-index.json>` on complete live evidence. The index binds the frozen contract digest (`contractSha256`), full revision, public base URL and a byte-verified publication inventory to all five films. Every evidence pointer provides a relative `file` and `sha256`. Each film supplies `calibration`, `holdout`, `all`, their corresponding `calibrationCapture`, `holdoutCapture`, `allCapture`, the audio report and an independent signed review. The publication inventory supplies the relative site paths and verified digests for each served runtime asset.

Each shot review records native beauty, clay and IDs, effects isolation, side/rear/above, moving transitions, actual playback and physical contacts. Include the observer, tested revision, URL, conditions, times, visibility, uncertainty and media evidence. For the six categories enter individual observed source/candidate values, units, fixed scale and its basis. Supply a direct measurement and paired source/candidate evidence for a disputed automated correspondence. Independently frozen source invisibility needs its own evidence. The release checker rejects missing reports, incomplete sequences, stale files, unaddressed uncertainty, values at or above 5% and incomplete reviews. The full 1,407-frame source comparison, device/browser tests, interaction response and published visual review are distinct obligations.

An independent reviewing agent must inspect synchronized full-resolution playback, the worst local pairs, all cut boundaries and altered camera/light poses. Keep the measured observations, source-dependent assumptions, optical tracking uncertainty, device coverage and art judgment visible in the resulting report.
