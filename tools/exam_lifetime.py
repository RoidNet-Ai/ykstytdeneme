#!/usr/bin/env python3
"""Play pro_lifetime for five exam apps at live Apple US price + RC link.
Never touches Apple discount records, never submits/publishes. Reuses the
guarded fleet_products_resume helpers. 429 hard stop inside helpers/http.
"""
import sys
sys.path.insert(0, "tools")
import fleet_products_resume as F

APPS5 = ["asvabprep", "ielts", "nclexrn", "realestateprep", "satprep"]
MODE = sys.argv[1] if len(sys.argv) > 1 else "state"
ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
APPLY = MODE == "apply"

def main():
    apps = [a for a in APPS5 if not ONLY or a == ONLY]
    assert apps, ONLY
    ptoken = F.play_token()
    asc = F.Asc(F.asc_token())
    rc_map = F.rc_discover([f"com.roidnet.{a}" for a in apps]) if F.RC_KEY else {}
    for app in apps:
        pkg = f"com.roidnet.{app}"
        info = asc.read_app(pkg)
        if info is None:
            F.log("SKIP_NO_APPLE_IDENTITY", pkg); continue
        e = info["iaps"].get(f"{pkg}.pro_lifetime")
        apple_us = next((p for t, p in (e or {}).get("prices", []) if t == "USA"), None)
        F.log("APPLE_LIFETIME", pkg, "record", bool(e), "us", apple_us,
              "state", (e["obj"]["attributes"].get("state") if e else None))
        if not apple_us:
            F.log("SKIP_NO_LIVE_APPLE_PRICE", pkg); continue
        target = float(apple_us)
        play = F.Play(ptoken, pkg)
        subs, otps = play.read()
        pid = F.play_pid(pkg, "pro_lifetime")
        us, _ = play.us_price(subs, otps, "pro_lifetime")
        F.log("PLAY_LIFETIME_BEFORE", pkg, pid, "exists", pid in otps, "us", F.fmt(us))
        rc_state = None
        if pkg in rc_map:
            proj, rc_apps = rc_map[pkg]
            rc_state = F.rc_read(pkg, proj, rc_apps)
        if not APPLY:
            continue
        live = bool(play.production_live()) or bool(info["live"])
        play.ensure_otp(app, "pro_lifetime", target, otps, live)
        subs, otps = play.read()
        us, _ = play.us_price(subs, otps, "pro_lifetime")
        states = [po.get("state") for po in otps.get(pid, {}).get("purchaseOptions", [])]
        langs = sorted(l.get("languageCode") for l in otps.get(pid, {}).get("listings", []))
        F.log("PLAY_LIFETIME_AFTER", pkg, pid, "exists", pid in otps, "us", F.fmt(us),
              "target", F.fmt(target), "states", states, "langs", langs)
        if pid not in otps or us is None or abs(us - target) >= 0.005:
            F.log("PLAY_LIFETIME_NOT_VERIFIED", pkg); continue
        if pkg in rc_map and rc_state is not None:
            proj, rc_apps = rc_map[pkg]
            wanted = [("pro_lifetime", "play_store", pid, "non_consumable"),
                      ("pro_lifetime", "app_store", f"{pkg}.pro_lifetime", "non_consumable")]
            F.rc_apply(pkg, proj, rc_apps, rc_state, wanted)
            F.log("RC_READBACK_BEGIN", pkg)
            F.rc_read(pkg, proj, rc_apps)
    F.log("RESULT done", MODE)

if __name__ == "__main__":
    main()
