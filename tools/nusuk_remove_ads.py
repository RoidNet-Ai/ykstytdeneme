#!/usr/bin/env python3
"""Guarded remove-ads product setup for nusuk.hajj.omra only.
Muhammad decision 2026-12-21: one lifetime remove-ads purchase, small
price, no content locked, no subscriptions. Never submits/publishes.
"""
import sys
sys.path.insert(0, "tools")
import fleet_products_resume as F

PKG = "com.roidnet.nusuk.hajj.omra"
SUF = "remove_ads_lifetime"
PRICE = 4.99
MODE = sys.argv[1] if len(sys.argv) > 1 else "state"
APPLY = MODE == "apply"

def main():
    ptoken = F.play_token()
    play = F.Play(ptoken, PKG)
    live = play.production_live()
    F.log("PLAY_LIVE", PKG, live)
    subs, otps = play.read()
    F.log("PLAY_SUBS", sorted(subs), "OTPS", sorted(otps))
    pid = F.play_pid(PKG, SUF)
    us, _ = play.us_price(subs, otps, SUF)
    F.log("PLAY_REMOVE_ADS", pid, "exists", pid in otps, "us", F.fmt(us))
    asc = F.Asc(F.asc_token())
    info = asc.read_app(PKG)
    F.log("ASC_APP_EXISTS", info is not None)
    if info:
        F.log("ASC_LIVE", info.get("live"), "IAPS", sorted(info["iaps"].keys()))
        e = info["iaps"].get(pid)
        if e:
            F.log("ASC_REMOVE_ADS", e["obj"]["attributes"].get("state"),
                  e.get("prices"))
    rc_map = F.rc_discover([PKG]) if F.RC_KEY else {}
    F.log("RC_FOUND", PKG in rc_map)
    if PKG in rc_map:
        proj, apps = rc_map[PKG]
        F.log("RC_PROJECT", proj["id"], proj.get("name"))
        F.rc_read(PKG, proj, apps)
    else:
        projects = F.rc_items("/projects?limit=100") if F.RC_KEY else []
        named = [(p["id"], p.get("name")) for p in projects
                 if "nusuk" in str(p.get("name", "")).lower()]
        F.log("RC_PROJECTS_NAMED_NUSUK", named)
    if not APPLY:
        F.log("RESULT state done"); return
    F.log("RESULT apply not implemented in state script")
if __name__ == "__main__":
    main()
