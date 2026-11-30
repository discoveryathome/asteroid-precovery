"""Identity and footprint check for an STScI DSS cutout that should come from plate S655/03YK.

Usage: python check_s655.py PARENT.fits REQ_RA REQ_DEC OUT_SUBCUTOUT.fits OUT_JSON

Checks (each reported separately; nothing here is a scientific verdict):
  1. Header identity: REGION == S655, PLATEID == 03YK, DATE-OBS on 1983-07-10.
  2. WCS positive control: the request centre maps to within 2 px of the image centre.
  3. Footprint: the published 1983-07-10 position falls inside the image with margin.
Then writes a native-pixel sub-cutout (header copied, CNPIX shifted) around the
published position, so a small file can be committed instead of the parent.
"""
import hashlib, json, sys
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

PUB_RA, PUB_DEC = 243.69975000000005, -12.22888888888889
PUB_TIME = '1983-07-10T11:46:27.840'   # published 1983 July 10.4906 (from the frozen inventory)
HALF_ARCSEC = 255 / 2                  # 4.25' box, matching the original STScI probes

parent, req_ra, req_dec, out_fits, out_json = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5]
raw = open(parent, 'rb').read()
with fits.open(parent) as hd:
    h = hd[0].header.copy(); data = hd[0].data
ny, nx = data.shape
w = WCS(h)
res = dict(parent_file=parent, parent_sha256=hashlib.sha256(raw).hexdigest(), parent_bytes=len(raw),
           NAXIS1=nx, NAXIS2=ny)
for k in ('REGION', 'PLATEID', 'PLTLABEL', 'DATE-OBS', 'EXPOSURE', 'SURVEY', 'TELESCOP', 'EMULSION', 'FILTER',
          'CNPIX1', 'CNPIX2', 'XPIXELSZ', 'PLTSCALE'):
    res[k] = h.get(k)
res['identity_ok'] = (str(h.get('REGION')).strip() == 'S655' and str(h.get('PLATEID')).strip() == '03YK'
                      and str(h.get('DATE-OBS', '')).startswith('1983-07-10'))

cx, cy = w.all_world2pix([[req_ra, req_dec]], 0)[0]
res['request_centre_pix'] = [float(cx), float(cy)]
res['image_centre_pix'] = [(nx - 1) / 2, (ny - 1) / 2]
res['wcs_control_offset_pix'] = float(np.hypot(cx - (nx - 1) / 2, cy - (ny - 1) / 2))
res['wcs_control_ok'] = res['wcs_control_offset_pix'] < 2.0

x, y = w.all_world2pix([[PUB_RA, PUB_DEC]], 0)[0]
scale = abs(h['XPIXELSZ'] * h['PLTSCALE'] / 1000)  # arcsec per pixel
half = int(np.ceil(HALF_ARCSEC / scale))
res['published_position_pix'] = [float(x), float(y)]
res['pixel_scale_arcsec'] = scale
res['published_position_margin_pix'] = float(min(x, y, nx - 1 - x, ny - 1 - y))
res['footprint_ok'] = res['published_position_margin_pix'] > half
# round trip of the published position through the WCS
rra, rdec = w.all_pix2world([[x, y]], 0)[0]
res['roundtrip_arcsec'] = float(np.hypot((rra - PUB_RA) * np.cos(np.radians(PUB_DEC)), rdec - PUB_DEC) * 3600)

if res['identity_ok'] and res['footprint_ok']:
    x0, y0 = int(round(x)) - half, int(round(y)) - half
    x1, y1 = x0 + 2 * half + 1, y0 + 2 * half + 1
    sub = data[y0:y1, x0:x1].copy()
    oh = h.copy()
    oh['CNPIX1'] = h.get('CNPIX1', 0) + x0
    oh['CNPIX2'] = h.get('CNPIX2', 0) + y0
    oh['HISTORY'] = f'Sub-cutout [{x0}:{x1},{y0}:{y1}] (0-based, x then y) of STScI response sha256 {res["parent_sha256"]}'
    fits.PrimaryHDU(sub, header=oh).writeto(out_fits, overwrite=False)
    sw = WCS(oh)
    sx, sy = sw.all_world2pix([[PUB_RA, PUB_DEC]], 0)[0]
    res['subcutout'] = dict(file=out_fits, bounds_zero_based=[x0, x1, y0, y1], shape=list(sub.shape),
                            sha256=hashlib.sha256(open(out_fits, 'rb').read()).hexdigest(),
                            published_position_pix=[float(sx), float(sy)],
                            pixels_identical_to_parent=bool(np.array_equal(sub, data[y0:y1, x0:x1])),
                            wcs_shift_consistent=bool(abs(sx - (x - x0)) < 0.01 and abs(sy - (y - y0)) < 0.01))
res['published_time_utc'] = PUB_TIME
print(json.dumps(res, indent=2, default=str))
open(out_json, 'w').write(json.dumps(res, indent=2, default=str) + '\n')
