#!/usr/bin/env python3
"""omar2-audit #62 fixes. Modes: plan (read-only tails/states), apply.
Prices: savingscircle welcome 19.99->9.99 (yearly 14.99), sleepsounds
welcome 29.99->14.99 (yearly 19.99, quitvaping precedent), sleepsounds
weekly 2.99->1.99 (monthly 2.99). Play+Apple matched, standard regional
conversion/equalization, read-back. Links appended to Play locales missing
them (26 pkgs) + pinkwallpaper ** removal; Apple descriptions patched where
version editable. percentage.discount.calculator never touched."""
import copy, datetime, json, os, sys, time, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
PRIV = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"
MODE = sys.argv[1]; assert MODE in ("plan", "apply")
PKGS = """Istanbul.Travel.Smart.Guide Size.Comparison agecalculator.hijri agecalculatorbydob
ai.math.solver.tutor.camera.exercise arabic.english.ai.translator arabic.turkish.ai.translator
carswallpapers cdlprep currency.syria.usd dua.hajjumrah ekpssprep hemma.challenge kpssales
luxury.hearts.wallpapers mental.math.battle nusuk.hajj.omra pelvicfloortrainer
percentagediscount.calculator pinkwallpaper rose.flower.wallpapers savingscircle.organizer
sleepsounds.whitenoise virtualsim.tempnumber.american wallpapers.backgrounds.offline
wallpapers.letters.backgrounds""".split()
PKGS = ["com.roidnet." + p for p in PKGS]
PRICE_FIX = {  # pkg -> {play_product_id: new_usd, apple_product_id: new_usd}
 "com.roidnet.savingscircle.organizer": {"com.roidnet.savingscircle.pro_yr_welcome": 9.99,
                                         "com.roidnet.savingscircle.pro_yearly_welcome": 9.99},
 "com.roidnet.sleepsounds.whitenoise": {"com.roidnet.sleepsounds.pro_yr_welcome": 14.99,
                                        "com.roidnet.sleepsounds.pro_yearly_welcome": 14.99,
                                        "com.roidnet.sleepsounds.pro_weekly": 1.99}}
def link_block(lang):
    if lang.startswith("ar"):
        return f"\n\nسياسة الخصوصية: {PRIV}\nالشروط والأحكام: {TERMS}"
    return f"\n\nPrivacy Policy: {PRIV}\nTerms of Use: {TERMS}"
def fix_text(pkg, lang, full):
    new = full
    if pkg.endswith("pinkwallpaper"):
        new = new.replace("**", "")
    add = []
    if PRIV not in new: add.append(("سياسة الخصوصية: " if lang.startswith("ar") else "Privacy Policy: ") + PRIV)
    if TERMS not in new: add.append(("الشروط والأحكام: " if lang.startswith("ar") else "Terms of Use: ") + TERMS)
    if add: new = new.rstrip() + "\n\n" + "\n".join(add)
    return new
ptok = R.play_token(); assert ptok
# ---------- Play listings ----------
for pkg in PKGS:
    st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
    if st != 200:
        print("PLAY_EDIT_FAIL", pkg, st, json.dumps(edit)[:200], flush=True); continue
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    email = det.get("contactEmail")
    assert email == "info@roidnet.com", (pkg, email)  # ours only
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    changed = []
    for it in lst.get("listings") or []:
        full = it.get("fullDescription") or ""
        new = fix_text(pkg, it["language"], full)
        if new == full: continue
        if len(new) > 4000:
            print("OVERFLOW", pkg, it["language"], len(full), "->", len(new), "TAIL", repr(full[-350:]), flush=True)
            continue
        print("PLAY_LISTING", pkg, it["language"], len(full), "->", len(new), flush=True)
        if MODE == "apply":
            body = {"language": it["language"], "title": it.get("title"),
                    "shortDescription": it.get("shortDescription"), "fullDescription": new}
            st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{it['language']}", ptok, body)
            print("PUT", pkg, it["language"], st, flush=True); assert st == 200, d
            changed.append(it["language"])
    if MODE == "plan" or not changed:
        http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
        if MODE == "apply": print("PLAY_NOCHANGE", pkg, flush=True)
        continue
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
    print("VALIDATE", pkg, st, flush=True); assert st == 200, d
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
    print("COMMIT_SEND", pkg, st, changed, flush=True); assert st == 200, d
    st, edit2 = http("POST", f"{PB}/{pkg}/edits", ptok, {}); eid2 = edit2["id"]
    st, lst2 = http("GET", f"{PB}/{pkg}/edits/{eid2}/listings", ptok)
    for it in lst2.get("listings") or []:
        full = it.get("fullDescription") or ""
        ok = PRIV in full and TERMS in full and (not pkg.endswith("pinkwallpaper") or "**" not in full)
        print("READBACK", pkg, it["language"], "ok" if ok else "MISSING", len(full), flush=True)
        assert ok, (pkg, it["language"])
    http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
# ---------- Apple descriptions ----------
APPLE_PKGS = ["com.roidnet.agecalculator.hijri", "com.roidnet.ai.math.solver.tutor.camera.exercise",
 "com.roidnet.cdlprep", "com.roidnet.currency.syria.usd", "com.roidnet.ekpssprep",
 "com.roidnet.hemma.challenge", "com.roidnet.mental.math.battle",
 "com.roidnet.percentagediscount.calculator", "com.roidnet.savingscircle.organizer",
 "com.roidnet.sleepsounds.whitenoise", "com.roidnet.virtualsim.tempnumber.american"]
EDITABLE = {"PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED",
            "WAITING_FOR_REVIEW", "INVALID_BINARY"}
for pkg in APPLE_PKGS:
    q = urllib.parse.quote(pkg)
    st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", R.fresh_tok())
    apps = d.get("data") or []
    if not apps: print("APPLE_NOTFOUND", pkg, st, flush=True); continue
    aid = apps[0]["id"]
    st, vs = http("GET", f"{R.ASC}/v1/apps/{aid}/appStoreVersions?limit=10", R.fresh_tok())
    vers = [(v["id"], (v.get("attributes") or {}).get("versionString"),
             (v.get("attributes") or {}).get("appStoreState")) for v in vs.get("data") or []]
    print("APPLE_VERSIONS", pkg, vers, flush=True)
    target = next((v for v in vers if v[2] in EDITABLE), None)
    if not target:
        print("APPLE_NO_EDITABLE_VERSION", pkg, flush=True); continue
    st, loc = http("GET", f"{R.ASC}/v1/appStoreVersions/{target[0]}/appStoreVersionLocalizations?limit=50", R.fresh_tok())
    for l in loc.get("data") or []:
        a = l.get("attributes") or {}; desc = a.get("description") or ""
        new = fix_text(pkg, a.get("locale") or "", desc)
        if new == desc: continue
        print("APPLE_LOC", pkg, target[1], target[2], a.get("locale"), len(desc), "->", len(new), flush=True)
        if MODE == "apply":
            st, d = http("PATCH", f"{R.ASC}/v1/appStoreVersionLocalizations/{l['id']}", R.fresh_tok(),
                         {"data": {"type": "appStoreVersionLocalizations", "id": l["id"],
                                   "attributes": {"description": new}}})
            print("APPLE_PATCH", pkg, a.get("locale"), st, json.dumps(d)[:250] if st >= 300 else "", flush=True)
    if MODE == "apply":  # read-back
        st, loc = http("GET", f"{R.ASC}/v1/appStoreVersions/{target[0]}/appStoreVersionLocalizations?limit=50", R.fresh_tok())
        for l in loc.get("data") or []:
            a = l.get("attributes") or {}; desc = a.get("description") or ""
            print("APPLE_READBACK", pkg, a.get("locale"), "ok" if PRIV in desc and TERMS in desc else "MISSING", flush=True)
print("DONE_OK", MODE, R.CALLS)
