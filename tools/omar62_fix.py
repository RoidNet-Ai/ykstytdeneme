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

TRIMS = [
 ("sleepsounds.whitenoise", "de-DE", "Genieße entspannende Schlafgeräusche, Regengeräusche und weißes Rauschen und wache erfrischt auf.", ""),
 ("sleepsounds.whitenoise", "de-DE", "Für Support und Anfragen: info@roidnet.com", "Support: info@roidnet.com"),
 ("sleepsounds.whitenoise", "es-ES", "Disfruta de sonidos para dormir relajantes, sonidos de lluvia y ruido blanco, y despierta renovado.", ""),
 ("sleepsounds.whitenoise", "es-ES", "Para soporte y consultas: info@roidnet.com", "Soporte: info@roidnet.com"),
 ("sleepsounds.whitenoise", "fr-FR", "Profitez de sons pour dormir relaxants, de sons de pluie et de bruit blanc, et réveillez-vous reposé.", ""),
 ("sleepsounds.whitenoise", "fr-FR", "Pour assistance et questions : info@roidnet.com", "Assistance : info@roidnet.com"),
 ("sleepsounds.whitenoise", "tr-TR", "Rahatlatıcı uyku sesleri, yağmur sesleri ve beyaz gürültünün tadını çıkar; derin uykudan dinlenmiş uyan.", ""),
 ("sleepsounds.whitenoise", "tr-TR", "Destek ve sorularınız için: info@roidnet.com", "Destek: info@roidnet.com"),
 ("virtualsim.tempnumber.american", "ar", "وهو غير تابع أو مرتبط أو معتمد أو مصدق أو متصل رسمياً بأي شكل من الأشكال مع", "وهو غير تابع أو مرتبط رسميًا بـ"),
 ("virtualsim.tempnumber.american", "ar", "جميع أسماء المنتجات والشركات هي علامات تجارية لأصحابها المعنيين.", "العلامات التجارية لأصحابها."),
 ("virtualsim.tempnumber.american", "ar", "للدعم والاستفسارات: info@roidnet.com", "الدعم: info@roidnet.com"),
]
def fix_text(pkg, lang, full):
    new = full
    for suf, lg, old, rep in TRIMS:
        if pkg.endswith(suf) and lang == lg and old in new:
            new = new.replace(old, rep).replace("  ", " ")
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

# ---------- Prices (Apple first, then Play, read-back both) ----------
def apple_current(sid):
    rows, inc, st = R.asc_all(R.fresh_tok(), f"/v1/subscriptions/{sid}/prices?include=subscriptionPricePoint,territory&limit=200")
    points = {i["id"]: i.get("attributes") or {} for i in inc if i.get("type") == "subscriptionPricePoints"}
    cur, future = {}, {}
    today = datetime.date.today().isoformat()
    for row in rows:
        ppid = (((row.get("relationships") or {}).get("subscriptionPricePoint") or {}).get("data") or {}).get("id")
        terr = R.terr_of(row, inc); sd = (row.get("attributes") or {}).get("startDate")
        if not (terr and ppid): continue
        if sd and sd > today: future[terr] = float(points.get(ppid, {}).get("customerPrice") or 0)
        elif not sd or sd <= today: cur[terr] = float(points.get(ppid, {}).get("customerPrice") or 0)
    return cur, future
def apple_price_fix(pkg, targets):
    q = urllib.parse.quote(pkg)
    st, d = http("GET", f"{R.ASC}/v1/apps?filter[bundleId]={q}&limit=5", R.fresh_tok())
    aid = d["data"][0]["id"]
    groups, _, _ = R.asc_all(R.fresh_tok(), f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    subs = {}
    for g in groups:
        rows, _, _ = R.asc_all(R.fresh_tok(), f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")
        for s in rows: subs[(s.get("attributes") or {}).get("productId")] = s["id"]
    for pid, usd in targets.items():
        sid = subs[pid]
        cur, fut = apple_current(sid)
        print("APPLE_PRICE_BEFORE", pid, cur.get("USA"), "territories", len(cur), flush=True)
        if MODE == "plan": continue
        # find USA price point == target
        pts, _, st = R.asc_all(R.fresh_tok(), f"/v1/subscriptions/{sid}/pricePoints?filter[territory]=USA&limit=200")
        pp = next((x for x in pts if abs(float((x.get("attributes") or {}).get("customerPrice") or 0) - usd) < 0.001), None)
        assert pp, (pid, usd, len(pts))
        st, d = http("POST", f"{R.ASC}/v1/subscriptionPrices", R.fresh_tok(), {"data": {
            "type": "subscriptionPrices", "attributes": {"preserveCurrentPrice": False},
            "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                              "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": pp["id"]}}}}})
        print("APPLE_INITIAL_POST", pid, st, json.dumps(d)[:250] if st >= 300 else "", flush=True)
        time.sleep(2)
        cur, fut = apple_current(sid)
        print("APPLE_PRICE_AFTER_INITIAL", pid, cur.get("USA"), "future_usa", fut.get("USA"), flush=True)
        if abs((cur.get("USA") or 0) - usd) > 0.001:
            # scheduled per-territory equalized prices, start tomorrow
            eq, _, st = R.asc_all(R.fresh_tok(), f"/v1/subscriptionPricePoints/{pp['id']}/equalizations?limit=200&include=territory")
            target = {"USA": pp["id"]}
            for e in eq:
                terr = (e.get("attributes") or {}).get("territory") or R.terr_of(e, [])
                if terr: target[terr] = e["id"]
            start = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
            ok = 0
            for terr, ppid in target.items():
                st, d = http("POST", f"{R.ASC}/v1/subscriptionPrices", R.fresh_tok(), {"data": {
                    "type": "subscriptionPrices",
                    "attributes": {"preserveCurrentPrice": False, "startDate": start},
                    "relationships": {"subscription": {"data": {"type": "subscriptions", "id": sid}},
                                      "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints", "id": ppid}},
                                      "territory": {"data": {"type": "territories", "id": terr}}}}})
                if st < 300: ok += 1
                else: print("APPLE_SCHED_FAIL", pid, terr, st, json.dumps(d)[:200], flush=True)
                time.sleep(0.3)
            print("APPLE_SCHEDULED", pid, ok, "/", len(target), "start", start, flush=True)
            cur, fut = apple_current(sid)
            print("APPLE_PRICE_READBACK", pid, "current_usa", cur.get("USA"), "future_usa", fut.get("USA"), flush=True)
            assert abs((fut.get("USA") or 0) - usd) < 0.001, pid
def play_price_fix(pkg, targets):
    subs, s1 = R.play_list(ptok, pkg, "subscriptions")
    reqs = []
    for sub in subs:
        pid = sub.get("productId")
        if pid not in targets: continue
        usd = targets[pid]; nd = copy.deepcopy(sub)
        conv = R.convert(ptok, pkg, usd); assert conv, pid
        converted = conv.get("convertedRegionPrices") or {}
        for bp in nd.get("basePlans") or []:
            for cfg in bp.get("regionalConfigs") or []:
                rc = cfg["regionCode"]
                cfg["price"] = R.money(usd) if rc == "US" else (converted.get(rc) or {}).get("price") or cfg.get("price")
            other = conv.get("convertedOtherRegionsPrice") or {}
            if bp.get("otherRegionsConfig") is not None:
                for k in ("usdPrice", "eurPrice"):
                    if other.get(k): bp["otherRegionsConfig"][k] = other[k]
            bp.pop("state", None)
        reqs.append({"subscription": nd, "updateMask": "basePlans",
                     "regionsVersion": conv.get("regionVersion") or sub.get("regionsVersion"),
                     "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"})
        print("PLAY_PRICE_TARGET", pid, "->", usd, flush=True)
    if MODE == "apply" and reqs:
        st, d = http("POST", f"{PB}/{pkg}/subscriptions:batchUpdate", ptok, {"requests": reqs})
        print("PLAY_BATCH", pkg, st, json.dumps(d)[:300] if st != 200 else "", flush=True)
        assert st == 200, d
    # read-back all products + pairwise region checks
    subs, _ = R.play_list(ptok, pkg, "subscriptions")
    byid = {}
    for sub in subs:
        for bp in sub.get("basePlans") or []:
            byid[sub["productId"]] = {c["regionCode"]: R.val(c["price"]) for c in bp.get("regionalConfigs") or [] if c.get("price")}
    for pid, regs in byid.items():
        print("PLAY_READBACK", pid, regs.get("US"), "regions", len(regs), flush=True)
    pairs = [("pro_yr_welcome", "pro_yearly"), ("pro_weekly", "pro_monthly")]
    for a, b in pairs:
        ka = next((k for k in byid if k.endswith(a)), None); kb = next((k for k in byid if k.endswith(b)), None)
        if ka and kb:
            bad = [r for r in byid[ka] if r in byid[kb] and not byid[ka][r] < byid[kb][r]]
            print("PLAY_PAIR_CHECK", ka, "<", kb, "bad_regions", bad, flush=True)
            if MODE == "apply": assert not bad, (ka, kb, bad)
for pkg, targets in PRICE_FIX.items():
    apple_targets = {k: v for k, v in targets.items() if "yearly_welcome" in k or k.endswith("pro_weekly")}
    play_targets = {k: v for k, v in targets.items() if "yr_welcome" in k or k.endswith("pro_weekly")}
    apple_price_fix(pkg, apple_targets)
    play_price_fix(pkg, play_targets)
# RevenueCat: search products by store identifier across projects
RC = "https://api.revenuecat.com/v2"; key = os.environ.get("REVENUECAT_DEV_KEY", "").strip()
def rc_all(path):
    rows, url = [], path
    while url:
        st, d = http("GET", RC + url, key)
        if st >= 400: return rows, st
        rows += d.get("items", []); nxt = d.get("next_page")
        url = nxt.replace(RC, "") if nxt else None
    return rows, 200
projects, _ = rc_all("/projects?limit=100")
hits = 0
for pr in projects:
    prods, _ = rc_all(f"/projects/{pr['id']}/products?limit=100")
    for p in prods:
        si = p.get("store_identifier") or ""
        if "savingscircle" in si or "sleepsounds" in si:
            hits += 1; print("RC_PRODUCT", pr["id"], si, p.get("app_id"), flush=True)
print("RC_HITS", hits, "projects", len(projects), flush=True)
print("DONE_OK", MODE, R.CALLS)
