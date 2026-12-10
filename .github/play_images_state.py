"""Read-only: are the images live in the Play listing the ones in this repo?

Lists every image the listing serves per language, downloads each one at full
size, and diffs it against the file fastlane/ holds for that language and slot.
Prints one line per image and a summary; never writes to the listing.

  python3 .github/play_images_state.py com.roidnet.ykstytdeneme
"""
import io
import sys

import numpy as np
import requests
from google.auth.transport.requests import AuthorizedSession
from google.oauth2 import service_account
from PIL import Image

pkg = sys.argv[1]
creds = service_account.Credentials.from_service_account_file(
    'play-sa.json', scopes=['https://www.googleapis.com/auth/androidpublisher']
)
s = AuthorizedSession(creds)
B = f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}'

edit = s.post(B + '/edits', json={})
edit.raise_for_status()
eid = edit.json()['id']

M = 'fastlane/metadata/android'
KINDS = (('featureGraphic', f'{M}/{{lang}}/images/featureGraphic.png'),
         ('phoneScreenshots', f'{M}/{{lang}}/images/phoneScreenshots'))

lst = s.get(f'{B}/edits/{eid}/listings')
print('LISTINGS', lst.status_code)
total = same = 0
for l in lst.json().get('listings', []):
    lang = l['language']
    for kind, pattern in KINDS:
        r = s.get(f'{B}/edits/{eid}/listings/{lang}/{kind}')
        if r.status_code != 200:
            continue
        imgs = r.json().get('images', [])
        if not imgs:
            continue
        print(f'LIVE {lang} {kind} n={len(imgs)}')
        for i, im in enumerate(imgs):
            print(f'  {i} id={im.get("id")} url={im.get("url")}')

        # the same files the upload would send, in the order Play keeps them
        if kind == 'featureGraphic':
            local = [pattern.format(lang=lang)]
        else:
            import glob
            local = sorted(glob.glob(pattern.format(lang=lang) + '/*.png'))

        for i, im in enumerate(imgs):
            total += 1
            if i >= len(local):
                print(f'READBACK {lang} {kind} {i + 1}/{len(imgs)} no repo file')
                continue
            raw = requests.get(im['url'] + '=s0', timeout=120).content
            live = Image.open(io.BytesIO(raw)).convert('RGB')
            mine = Image.open(local[i]).convert('RGB')
            a = np.asarray(live, dtype=np.int16)
            b = np.asarray(mine, dtype=np.int16)
            if a.shape != b.shape:
                print(f'READBACK {lang} {kind} {i + 1}/{len(imgs)} live '
                      f'{live.width}x{live.height} repo {mine.width}x{mine.height} '
                      f'SIZE MISMATCH {local[i]}')
                continue
            mean = float(np.abs(a - b).mean())
            ok = mean == 0.0
            same += ok
            print(f'READBACK {lang} {kind} {i + 1}/{len(imgs)} live {live.width}x'
                  f'{live.height} repo {mine.width}x{mine.height} mean {mean:.4f} '
                  f'{"IDENTICAL" if ok else "MISMATCH " + local[i]}')

s.delete(f'{B}/edits/{eid}')
print(f'READBACK SUMMARY {same} of {total} live images pixel-identical to the repo, '
      f'{total - same} mismatched')
