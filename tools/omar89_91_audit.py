#!/usr/bin/env python3
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok=R.play_token(); assert ptok
PKGS=("com.roidnet.arabic.english.ai.translator","com.roidnet.arabic.turkish.ai.translator","com.roidnet.dua.hajjumrah","com.roidnet.carswallpapers","com.roidnet.rose.flower.wallpapers","com.roidnet.luxury.hearts.wallpapers")
for pkg in PKGS:
    print("PKG",pkg,flush=True)
    for ep in ("subscriptions?pageSize=50","oneTimeProducts?pageSize=50"):
        st,d=http("GET",f"{PB}/{pkg}/{ep}",ptok)
        print(ep,st,json.dumps(d,ensure_ascii=False)[:6000],flush=True)
    eid=None
    for a in range(6):
        st,edit=http("POST",f"{PB}/{pkg}/edits",ptok,{})
        if st==200: eid=edit["id"]; break
        time.sleep(10)
    assert eid,(pkg,edit)
    st,det=http("GET",f"{PB}/{pkg}/edits/{eid}/details",ptok)
    print("DETAILS",st,det.get("contactEmail"),det.get("defaultLanguage"),flush=True)
    st,lst=http("GET",f"{PB}/{pkg}/edits/{eid}/listings",ptok)
    for it in lst.get("listings") or []:
        print(f"===LISTING {pkg} {it['language']} title={it.get('title')!r} short={it.get('shortDescription')!r}")
        print(it.get("fullDescription") or "")
        print("===END")
    http("DELETE",f"{PB}/{pkg}/edits/{eid}",ptok)
print("AUDIT_OK",flush=True)
