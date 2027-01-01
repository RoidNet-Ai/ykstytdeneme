import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok=R.play_token()
for pkg in ["com.roidnet.securityplusprep","com.roidnet.ekpssprep"]:
    st,edit=http("POST",f"{PB}/{pkg}/edits",ptok,{}); eid=edit["id"]
    st,lst=http("GET",f"{PB}/{pkg}/edits/{eid}/listings",ptok)
    for it in lst["listings"]:
        print(f"FULL_BEGIN {pkg} {it['language']}")
        print(it.get("fullDescription") or "")
        print(f"FULL_END {pkg} {it['language']}")
    http("DELETE",f"{PB}/{pkg}/edits/{eid}",ptok)
print("DUMP_OK")
