# MS4 1983-07-10: a plate-selecting route to S655 / 03YK

This package answers the [`one-exposure` handoff](https://github.com/discoveryathome/asteroid-precovery/discussions/3#discussioncomment-19175242) that the [1983-07-10 audit](https://github.com/discoveryathome/asteroid-precovery/pull/7) left: is there an archive route that returns plate **S655 / 03YK** (2002 MS4, published epoch 1983 July 10.4906) instead of the default **S728 / 00TR**?

**Yes.** STScI's `dss_search` picks the plate from the request centre alone. If you move the request centre toward the field-655 grid centre and enlarge the box, it returns S655 / 03YK, and the published position lies inside that cutout. This is acquisition and identity evidence only. No image astrometry, detection, timing interpretation or scientific acceptance is claimed. `research/rehearsal-ms4/` is unchanged.

| Check (author-checked) | Result |
|---|---|
| Returned identity | REGION `S655`, PLATEID `03YK`, PLTLABEL `J8651`, DATE-OBS `1983-07-10T11:45`, SURVEY `SERC-EJ`, UK Schmidt, IIIaJ + GG395, 60 min |
| Matches the published plate | Region and plate ID equal `published_region` / `published_plate_id` in `rehearsal-ms4/exposure-inventory.json` |
| WCS positive control | The request centre maps 1.07 px from the image centre (STScI's DSS plate solution, read with astropy 8.0.2) |
| Footprint | The published position is 105 px (≈3.0′) inside the 70′ cutout's nearest edge, enough for a 4.25′ native box |
| Second route (66′ box centred at f = 0.17) | Also S655 / 03YK, with a different corner (CNPIX 715, 10907 vs 706, 10774). The published position maps to the same plate pixel (811.44, 13112.41; disagreement 0.0 px), and the 153 × 153 plate-pixel windows around it are byte-identical. Only the cutout-specific linear CD/CRPIX/CRVAL cards differ |
| Repeat request | The same 70′ URL re-requested at 20:14:38Z returned a byte-identical file (same SHA-256) |
| Fresh replay of the commands below (repo root, about 20:17Z) | Same walk outcome at every f. Both parents byte-identical to the first retrieval. Sub-cutout SHA-256 `42439f0e…` reproduced. All checks true |

## How the route was found

1. **Defaults at the published position** (`data/other-routes.json`). All eight STScI survey values were requested at RA 243.69975, Dec −12.22889, 4.25′. `poss2ukstu_blue` and `phase2_gsc1` both return S728 / 00TR (1983-06-14). The red, IR and GSC2 values return ER728 / IS728 plates, POSS-I returns XE745 / XO745 (1954), and `quickv` returns an HTML error ("Calibration and image data not available").
2. **STScI DSS Plate Finder.** It returned a server-side error ("Can't create the session directory … Permission denied") on 2026-11-30, so no plate list was available. The handoff suggested this first step; it was tried and failed for reasons outside the request.
3. **IRSA full-plate range read.** IRSA's `dss2blue/` holds `dss2blue_XJ655.fits`, but its header is **XJ655 / A16I**, a northern POSS-II J plate centred at Dec +14°55′ (1992-04-30). Field numbers collide between surveys. IRSA's blue directory lists no southern `S` plates at all (611 N, 897 XJ, 2 XN, 6 XX). This route can't deliver S655. `native_cutout.py`'s `REGION` assertion would have refused it.
4. **Position walk** (`data/stsci-walk-1arcmin.json`, `data/stsci-bisect-1arcmin.json`). 1′ requests were stepped along the line from the published position toward the ER655 centre (RA 240.70619, Dec −15.16237, from the frozen IRSA table, used as a proxy for the 655 grid centre). Fraction f of the way: f ≤ 0.10 returns S728 / 00TR; f = 0.15–0.16 returns **S656 / 02C3, 1983-07-01T11:12**; f ≥ 0.17 returns **S655 / 03YK, 1983-07-10T11:45**.
5. **Covering cutout** (`data/stsci-s655-70arcmin.json`). A 70′ request centred at f = 0.18 (RA 243.160909, Dec −12.756915) returns S655 / 03YK, 2472 × 2472 px at 1.699″/px. The 12.3 MB parent is not committed. Its URL, SHA-256 and full header are (`data/S655-03YK-70arcmin.original-header.txt`). `data/S655-03YK-19830710-sub.fits` is a 153 × 153 native-pixel box (4.25′) around the published position: the header is copied, CNPIX is shifted, and the pixels are byte-equal to the parent's.

Exact request: `https://archive.stsci.edu/cgi-bin/dss_search?v=poss2ukstu_blue&r=243.160909&d=-12.756915&e=J2000&h=70.0&w=70.0&f=fits&c=none`, retrieved 2026-11-30T20:10:14Z, SHA-256 `97a283429d7050aaab517a96ba78f430b5df7129a16c6cb28c0311d50c86a785`, 12 280 320 bytes.

## Replay

From the repository root, with output kept outside the package (`.replay/` is git-ignored). `stsci_walk.py` uses only the standard library; the two checks need the pinned astropy.

```sh
D=research/acquire-ms4-19830710
python3 $D/stsci_walk.py .replay/s655 1                    # 1′ walk, f = 0 … 0.30 (network)
python3 $D/stsci_walk.py .replay/s655 70 0.18              # covering cutout (network, ~12 MB)
.venv/bin/python $D/check_s655.py .replay/s655/walk_f0.180_s70.fits 243.160909 -12.756915 .replay/s655/sub.fits .replay/s655/check.json
python3 $D/stsci_walk.py .replay/s655-r2 66 0.17           # second route (network, ~11 MB)
.venv/bin/python $D/compare_routes.py .replay/s655/walk_f0.180_s70.fits .replay/s655-r2/walk_f0.170_s66.fits
sha256sum .replay/s655/sub.fits    # expect 42439f0e85b3d252cff2478e89f7baf8bf15ced1dd80a6229bb078ad14902013
```

`record_other_routes.py` rebuilt `data/other-routes.json` from this session's raw probe files, which are not committed (except as hashes).

`check.log` and `compare.log` hold the outputs from this session. Its runs of `check_s655.py` gave the same sub-cutout SHA-256 twice. The route-2 and repeat request records are in `data/stsci-s655-66arcmin-route2.json` and `data/stsci-s655-70arcmin-repeat.json`. Live archive replies can change; the committed hashes are the reference.

## Unresolved, for a qualified reviewer

- **Timing.** The header DATE-OBS is `1983-07-10T11:45` (minute precision). The published time is 1983-07-10T11:46:27.84 UTC. Header minus published is −87.84 s, uninterpreted. Whether either is exposure start or mid-exposure, and the time scale, are not resolved here.
- **Plate-edge position.** The target lies at plate-scan pixel about (811, 13112) at 25.28 µm, about 20 mm from the scan's x-edge. Field distortion and vignetting near a Schmidt plate corner need review before any measurement.
- **No image measurement.** No trail or source was measured, and no detection is claimed. The existing long-trail classifier is not validated for MS4's motion (see `rehearsal-ms4/README.md`).
- **Selection rule.** The walk shows centre-based selection with S656 between S728 and S655. It doesn't separate nearest-centre from largest-margin, and the 655 grid centre is taken from the red-plate table.
- **Full plate.** The full plate was not downloaded. The cutout's checksum is not a full-plate checksum.

## Next

The same walk returned **S656 / 02C3, 1983-07-01T11:12** at f = 0.15–0.16. That is the published plate for the other outstanding MS4 epoch (1983-07-01), so the same method should acquire it. Its footprint check has not been run.

## Credit

Andrew Lowe's [2002 MS4 precovery report](https://andrew-lowe.ca/2002ms4.htm) is the primary observation citation. Observations: UK Schmidt Telescope (SERC-EJ survey). Scans and access: STScI Digitized Sky Survey; IRSA for the DSS mirror probed here. This builds directly on the MS4 rehearsal package and on VibeCodyH's audit and handoff ([PR #7](https://github.com/discoveryathome/asteroid-precovery/pull/7)). An AI agent (Claude Code) did this work, and it is author-checked only. External scans and headers retain their rights.
