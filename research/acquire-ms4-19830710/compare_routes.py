"""Compare plate pixels around the published position in two STScI S655 cutouts
requested at different centres. Plate pixel = CNPIX + array index, so identical
plate pixels must have identical values if both come from the same scan.

Usage: python compare_routes.py A.fits B.fits [half_px]
"""
import hashlib, json, sys
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

PUB_RA, PUB_DEC = 243.69975000000005, -12.22888888888889
a, b = sys.argv[1], sys.argv[2]
half = int(sys.argv[3]) if len(sys.argv) > 3 else 76
out = {}
plates = []
for name in (a, b):
    with fits.open(name) as hd:
        h = hd[0].header; d = hd[0].data
    x, y = WCS(h).all_world2pix([[PUB_RA, PUB_DEC]], 0)[0]
    px, py = h['CNPIX1'] + x, h['CNPIX2'] + y   # published position in plate-scan pixels
    plates.append((h, d, px, py))
    out[name] = dict(sha256=hashlib.sha256(open(name, 'rb').read()).hexdigest(), REGION=h['REGION'], PLATEID=h['PLATEID'],
                     CNPIX=[h['CNPIX1'], h['CNPIX2']], shape=list(d.shape), published_position_plate_pix=[float(px), float(py)])
(ha, da, pxa, pya), (hb, db, pxb, pyb) = plates
out['plate_pix_disagreement'] = float(np.hypot(pxa - pxb, pya - pyb))
X0, Y0 = int(round(pxa)) - half, int(round(pya)) - half
win = lambda h, d: d[Y0 - h['CNPIX2']:Y0 - h['CNPIX2'] + 2 * half + 1, X0 - h['CNPIX1']:X0 - h['CNPIX1'] + 2 * half + 1]
wa, wb = win(ha, da), win(hb, db)
out['window_plate_pix_x0y0'] = [X0, Y0]
out['window_shapes'] = [list(wa.shape), list(wb.shape)]
out['window_pixels_identical'] = bool(wa.shape == wb.shape == (2 * half + 1,) * 2 and np.array_equal(wa, wb))
skip = {'NAXIS1', 'NAXIS2', 'CNPIX1', 'CNPIX2', 'DATE', 'OBJCTRA', 'OBJCTDEC', 'OBJCTX', 'OBJCTY', 'CHECKSUM', 'DATASUM'}
diff = sorted(k for k in set(ha) | set(hb) if k not in skip and k not in ('COMMENT', 'HISTORY', '') and str(ha.get(k)) != str(hb.get(k)))
out['header_keys_differing_excluding_cutout_geometry'] = diff
print(json.dumps(out, indent=2, default=str))
