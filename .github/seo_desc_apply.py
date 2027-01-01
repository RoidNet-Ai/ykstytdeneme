#!/usr/bin/env python3
"""Apply rich SEO descriptions (Muhammad 2027-01-01), worked apps only.
Play: PUT fullDescription per locale in .github/seo_rewrites.json, explicit
send commit, independent read-back exact match.
Apple: PREPARE_FOR_SUBMISSION versions get adapted description + fuller
keyword field; WAITING/READY versions are never touched except filling an
empty promotional text (editable without review). Never withdraw/submit.
External/client excluded. Hard stop on 429."""
import argparse, base64, hashlib, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

EXCLUDE = {"ttccoatings", "wassel.delivery.order", "wassel.delivery.order.admin",
           "percentagediscount.calculator"}
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"


def worked():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    return {s: p for s, p in data["apps"]
            if p.startswith("com.roidnet.") and s not in EXCLUDE}


def sha(t):
    return hashlib.sha256((t or "").encode()).hexdigest()[:12]


def play_apply(rewrites, apps, locales_filter=None):
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    s = AuthorizedSession(creds)
    PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"

    def req(m, url, body=None):
        r = s.request(m, url, json=body, timeout=60)
        if r.status_code == 429:
            print("HARD STOP play 429", flush=True); os._exit(2)
        try:
            d = r.json() if r.text else {}
        except Exception:
            d = {"raw": r.text[:300]}
        return r.status_code, d

    results = []
    for slug, entry in sorted(rewrites.items()):
        pkg = apps.get(slug)
        locales = entry.get("play") or {}
        if locales_filter:
            locales = {k: v for k, v in locales.items() if k in locales_filter}
        if not pkg or not locales:
            print("PLAY_SKIP", slug, "no pkg/locales", flush=True); continue
        st, ed = req("POST", f"{PB}/{pkg}/edits", {})
        if st != 200:
            print("PLAY_NO_RECORD", slug, st, flush=True)
            results.append({"slug": slug, "status": f"no_record_{st}"}); continue
        eid = ed["id"]
        st, li = req("GET", f"{PB}/{pkg}/edits/{eid}/listings")
        cur = {x["language"]: x for x in (li.get("listings") or [])}
        changed = []
        for loc, text in locales.items():
            if loc not in cur:
                print("PLAY_LOCALE_MISSING", slug, loc, flush=True); continue
            floor = 2000 if loc in ("zh-CN", "ja-JP", "ko-KR") else 2300
            if not (floor <= len(text) <= 3950):
                print("PLAY_LEN_GUARD", slug, loc, len(text), flush=True); continue
            old = cur[loc].get("fullDescription") or ""
            st, d = req("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{loc}",
                        {"language": loc, "title": cur[loc].get("title"),
                         "shortDescription": cur[loc].get("shortDescription"),
                         "fullDescription": text})
            print("PLAY_PUT", slug, loc, "old", len(old), "new", len(text), st, flush=True)
            if st == 200:
                changed.append(loc)
        if not changed:
            req("DELETE", f"{PB}/{pkg}/edits/{eid}")
            results.append({"slug": slug, "status": "no_change"}); continue
        st, d = req("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false", {})
        sent = st == 200
        print("PLAY_COMMIT_SEND", slug, st, str(d)[:250], flush=True)
        if not sent:
            st2, d2 = req("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=true", {})
            print("PLAY_COMMIT_NOT_SENT", slug, st2, str(d2)[:250], flush=True)
        # independent read-back
        st, ed2 = req("POST", f"{PB}/{pkg}/edits", {})
        rb = {}
        if st == 200:
            eid2 = ed2["id"]
            st, li2 = req("GET", f"{PB}/{pkg}/edits/{eid2}/listings")
            for x in (li2.get("listings") or []):
                if x["language"] in changed:
                    rb[x["language"]] = {
                        "len": len(x.get("fullDescription") or ""),
                        "exact": (x.get("fullDescription") or "") == locales[x["language"]],
                        "sha": sha(x.get("fullDescription"))}
            req("DELETE", f"{PB}/{pkg}/edits/{eid2}")
        print("PLAY_READBACK", slug, json.dumps(rb), "sent", sent, flush=True)
        results.append({"slug": slug, "changed": changed, "sent": sent, "readback": rb})
    return results


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class ASC:
    def __init__(self):
        self.token = None; self.at = 0; self.calls = 0

    def _token(self):
        if self.token and time.time() - self.at < 600:
            return self.token
        key = os.environ.get("ASC_KEY_P8") or ""
        if not key:
            raise SystemExit("ASC_KEY_P8 absent")
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, utils
        pem = key if "BEGIN" in key else (
            "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----\n")
        priv = serialization.load_pem_private_key(pem.encode(), None)
        now = int(time.time())
        head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
        pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 900,
                               "aud": "appstoreconnect-v1"}).encode())
        der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
        r, ss = utils.decode_dss_signature(der)
        self.token = f"{head}.{pay}.{b64u(r.to_bytes(32,'big') + ss.to_bytes(32,'big'))}"
        self.at = time.time()
        return self.token

    def call(self, method, path, body=None):
        url = path if path.startswith("http") else "https://api.appstoreconnect.apple.com" + path
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self._token()}", "Accept": "application/json",
            "Content-Type": "application/json"})
        self.calls += 1
        time.sleep(0.12)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8", "replace")
                return resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print("HARD STOP asc 429", flush=True); os._exit(2)
            try:
                return e.code, json.loads(e.read().decode() or "{}")
            except Exception:
                return e.code, {}

    def get_all(self, path, cap=500):
        items, url = [], path
        while url and len(items) < cap:
            st, d = self.call("GET", url)
            if st >= 400:
                return st, items
            items += d.get("data") or []
            url = (d.get("links") or {}).get("next")
        return 200, items


EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d⭐✅✔⚡✨🔥📌🎯📱💡🏆❓]+")
PRICE_LINE = re.compile(
    r"(\$\s?\d|\d+(\.\d+)?\s*(USD|دولار)|auto-?renew|renews automatically|"
    r"cancel anytime|يتجدد تلقائي|إلغاء الاشتراك|per month|per year|/month|/year|"
    r"شهريًا|سنويًا.*\$)", re.I)


def apple_adapt(text):
    lines = []
    for line in text.split("\n"):
        if PRICE_LINE.search(line) and "roidnet.com" not in line:
            continue
        line = EMOJI.sub("", line)
        line = line.replace("✅", "-").strip()
        lines.append(line)
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return out


def build_keywords(words, current):
    seen, out = set(), []
    stop = {"the", "a", "an", "and", "or", "for", "with", "app", "في", "من", "إلى", "على"}
    for w in words or []:
        for tok in re.split(r"[\s,،]+", str(w).strip()):
            t = tok.strip(" .|:-")
            if len(t) < 2 or t.lower() in stop or t.lower() in seen:
                continue
            seen.add(t.lower()); out.append(t)
    cand = ""
    for t in out:
        nxt = t if not cand else cand + "," + t
        if len(nxt) > 100:
            continue
        cand = nxt
    if len(cand) <= len(current or ""):
        return current
    return cand


def apple_apply(rewrites, apps):
    asc = ASC()
    st, all_apps = asc.get_all("/v1/apps?limit=200&fields[apps]=name,bundleId,primaryLocale")
    by_pkg = {p: s for s, p in apps.items()}
    matched = {}
    for a in all_apps:
        bid = (a.get("attributes") or {}).get("bundleId")
        if bid in by_pkg:
            matched[by_pkg[bid]] = a
    results = []
    # promo-only slugs may be passed with empty play but promo text
    for slug, entry in sorted(rewrites.items()):
        a = matched.get(slug)
        if not a:
            print("APPLE_NO_RECORD", slug, flush=True); continue
        st, vers = asc.get_all(
            f"/v1/apps/{a['id']}/appStoreVersions?limit=5&filter[platform]=IOS"
            "&fields[appStoreVersions]=versionString,appStoreState,releaseType")
        if not vers:
            continue
        v = vers[0]; va = v.get("attributes") or {}
        state = va.get("appStoreState")
        st, locs = asc.get_all(
            f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")
        play = entry.get("play") or {}
        for x in locs:
            xa = x.get("attributes") or {}
            loc = xa.get("locale") or ""
            base_loc = "ar" if loc.startswith("ar") else "en-US" if loc.startswith("en") else None
            attrs = {}
            if state == "PREPARE_FOR_SUBMISSION" and base_loc and play.get(base_loc):
                desc = apple_adapt(play[base_loc])
                if 1800 <= len(desc) <= 3950 and len(desc) > len(xa.get("description") or ""):
                    attrs["description"] = desc
                kw_words = entry.get("keywords_ar" if base_loc == "ar" else "keywords_en")
                kw = build_keywords(kw_words, xa.get("keywords") or "")
                if kw and kw != (xa.get("keywords") or "") and len(kw) >= 85:
                    attrs["keywords"] = kw
            if not (xa.get("promotionalText") or "").strip():
                promo_src = (entry.get("promo") or {}).get(base_loc or loc) or ""
                if not promo_src and play.get(base_loc or ""):
                    promo_src = re.split(r"[.\n]", apple_adapt(play[base_loc]))[0]
                promo = re.sub(r"\s+", " ", EMOJI.sub("", promo_src)).strip()[:170]
                if len(promo) >= 20:
                    attrs["promotionalText"] = promo
            if not attrs:
                print("APPLE_SKIP", slug, state, loc,
                      "desc", len(xa.get("description") or ""),
                      "kw", len(xa.get("keywords") or ""),
                      "promo", len(xa.get("promotionalText") or ""), flush=True)
                continue
            body = {"data": {"type": "appStoreVersionLocalizations",
                             "id": x["id"], "attributes": attrs}}
            st, d = asc.call("PATCH", f"/v1/appStoreVersionLocalizations/{x['id']}", body)
            print("APPLE_PATCH", slug, va.get("versionString"), state, loc,
                  sorted(attrs), {k: len(v2) for k, v2 in attrs.items()}, st,
                  str(d)[:200] if st >= 400 else "", flush=True)
            rb = {}
            if st < 400:
                st2, d2 = asc.call("GET", f"/v1/appStoreVersionLocalizations/{x['id']}")
                ra = ((d2.get("data") or {}).get("attributes") or {})
                rb = {k: {"len": len(ra.get(k) or ""),
                          "exact": (ra.get(k) or "") == attrs[k]} for k in attrs}
                print("APPLE_READBACK", slug, loc, json.dumps(rb), flush=True)
            results.append({"slug": slug, "state": state, "locale": loc,
                            "patched": sorted(attrs), "status": st, "readback": rb})
    print("ASC_CALLS", asc.calls, flush=True)
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["play", "apple", "both"], default="both")
    ap.add_argument("--slugs", default="")
    ap.add_argument("--locales", default="")
    args = ap.parse_args()
    rewrites = json.loads(Path(".github/seo_rewrites.json").read_text())
    if args.slugs:
        keep = {s.strip() for s in args.slugs.split(",") if s.strip()}
        rewrites = {k: v for k, v in rewrites.items() if k in keep}
    apps = worked()
    out = {}
    if args.mode in ("play", "both"):
        out["play"] = play_apply(rewrites, apps, {s.strip() for s in args.locales.split(",") if s.strip()} or None)
    if args.mode in ("apple", "both"):
        out["apple"] = apple_apply(rewrites, apps)
    Path("seo-apply-report.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("SUMMARY", json.dumps({
        "play_apps": len(out.get("play", [])),
        "play_sent": sum(1 for r in out.get("play", []) if r.get("sent")),
        "apple_patches": len(out.get("apple", [])),
        "apple_ok": sum(1 for r in out.get("apple", []) if r.get("status", 999) < 400)}))


if __name__ == "__main__":
    main()
