"""Probe which plate STScI dss_search returns as the request point moves from the
published 1983-07-10 MS4 position toward the field-655 grid centre.

Stdlib only. Writes each FITS response and a JSON log into OUTDIR.
Usage: python -I stsci_walk.py OUTDIR [size_arcmin] [f1 f2 ...]
"""
import hashlib, json, sys, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

RA0, DE0 = 243.69975000000005, -12.22888888888889   # published 1983-07-10 position
RA1, DE1 = 240.7061894, -15.1623693                 # ER655 centre (frozen IRSA table), proxy for the 655 grid centre
BASE = 'https://archive.stsci.edu/cgi-bin/dss_search'


def cards(b):
    d = {}
    for i in range(0, min(len(b), 28800 * 4), 80):
        c = b[i:i + 80].decode('ascii', 'replace')
        k = c[:8].strip()
        if k == 'END':
            break
        if c[8:10] == '= ':
            d[k] = c[10:].split('/')[0].strip().strip("'").strip()
    return d


def probe(out, ra, de, size, tag, survey='poss2ukstu_blue'):
    q = dict(v=survey, r=f'{ra:.6f}', d=f'{de:.6f}', e='J2000', h=str(size), w=str(size), f='fits', c='none')
    url = BASE + '?' + urllib.parse.urlencode(q)
    t = datetime.now(timezone.utc).isoformat()
    with urllib.request.urlopen(url, timeout=120) as r:
        b = r.read()
        status, ctype = r.status, r.headers.get('Content-Type')
    p = out / f'{tag}.fits'
    p.write_bytes(b)
    d = cards(b)
    rec = dict(tag=tag, url=url, retrieved_at=t, http_status=status, content_type=ctype, bytes=len(b),
               sha256=hashlib.sha256(b).hexdigest(), request_ra=ra, request_dec=de, size_arcmin=size,
               REGION=d.get('REGION'), PLATEID=d.get('PLATEID'), DATE_OBS=d.get('DATE-OBS'),
               PLTLABEL=d.get('PLTLABEL'), SURVEY=d.get('SURVEY'), EXPOSURE=d.get('EXPOSURE'))
    print(json.dumps(rec), flush=True)
    return rec


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    size = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    fs = [float(x) for x in sys.argv[3:]] or [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
    log = []
    for f in fs:
        ra, de = RA0 + f * (RA1 - RA0), DE0 + f * (DE1 - DE0)
        log.append(dict(fraction=f, **probe(out, ra, de, size, f'walk_f{f:.3f}_s{size:g}')))
    (out / f'walk_s{size:g}.json').write_text(json.dumps(log, indent=2) + '\n')
