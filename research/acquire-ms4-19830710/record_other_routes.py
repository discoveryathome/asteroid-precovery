"""Write the record of failed and negative routes (run from the session folder)."""
import glob, hashlib, json, os

P = 'repo/research/acquire-ms4-19830710/data/'


def cards(b):
    d = {}
    for i in range(0, min(len(b), 28800 * 4), 80):
        c = b[i:i + 80].decode('ascii', 'replace'); k = c[:8].strip()
        if k == 'END':
            break
        if c[8:10] == '= ':
            d[k] = c[10:].split('/')[0].strip().strip("'").strip()
    return d


rec = []
b = open('probe/XJ655.hdr.bin', 'rb').read(); d = cards(b)
rec.append(dict(route='IRSA DSS2 blue full plate, header byte range',
                url='https://irsa.ipac.caltech.edu/data/DSS/images/dss2blue/dss2blue_XJ655.fits',
                request='HTTP Range bytes=0-28799', retrieved_at='2026-11-30T20:07:58Z', http_status=206,
                content_range='bytes 0-28799/1061694720', last_modified='Sat, 22 Nov 2008 02:05:01 GMT',
                range_sha256=hashlib.sha256(b).hexdigest(), REGION=d['REGION'], PLATEID=d['PLATEID'],
                DATE_OBS=d['DATE-OBS'], TELESCOP=d['TELESCOP'], PLTLABEL=d['PLTLABEL'],
                plate_centre_header='16 02 16.87 +14 54 48.9',
                outcome='rejected: field-number collision; XJ655 is a northern POSS-II J plate (1992-04-30), not SERC S655'))
rec.append(dict(route='IRSA DSS2 blue directory listing',
                url='https://irsa.ipac.caltech.edu/data/DSS/images/dss2blue/', retrieved_at='2026-11-30 about 20:07Z',
                http_status=200, response_sha256=hashlib.sha256(open('probe/dss2blue_index.html', 'rb').read()).hexdigest(),
                file_prefix_counts={'N': 611, 'XJ': 897, 'XN': 2, 'XX': 6},
                outcome='no southern S-region blue plate is listed, so there is no S655 file to range-read'))
rec.append(dict(route='STScI DSS Plate Finder', url='https://archive.stsci.edu/cgi-bin/dss_plate_finder',
                request='POST ra=16 14 47.94, dec=-12 13 44.0, equinox=J2000, height=4.25, width=4.25, format=FITS, save=Display, action=Find plates',
                retrieved_at='2026-11-30T20:07:59Z', http_status=200,
                response_sha256=hashlib.sha256(open('probe/platefinder.html', 'rb').read()).hexdigest(),
                outcome="server-side error: \"Can't create the session directory /archive/data6/tmp/dpf_...! Permission denied\"; no plate list returned"))
for f in sorted(glob.glob('probe/stsci/*.fits')):
    b = open(f, 'rb').read(); d = cards(b); v = os.path.basename(f)[:-5]
    rec.append(dict(route='STScI dss_search default at the published position', survey=v,
                    url=f'https://archive.stsci.edu/cgi-bin/dss_search?v={v}&r=243.69975000000005&d=-12.22888888888889&e=J2000&h=4.25&w=4.25&f=fits&c=none',
                    retrieved_at_window='2026-11-30T20:08:33Z..20:08:44Z', bytes=len(b), sha256=hashlib.sha256(b).hexdigest(),
                    REGION=d.get('REGION'), PLATEID=d.get('PLATEID'), DATE_OBS=d.get('DATE-OBS'), PLTLABEL=d.get('PLTLABEL'),
                    SURVEY=d.get('SURVEY'),
                    outcome=('not S655/03YK' if d.get('REGION') else
                             'HTML error: "Calibration and image data not available for field data..." (GetImage aborted)')))
open(P + 'other-routes.json', 'w').write(json.dumps(rec, indent=2) + '\n')
print(len(rec), 'records')
