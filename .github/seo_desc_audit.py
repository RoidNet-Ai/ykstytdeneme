#!/usr/bin/env python3
"""SEO description length audit, worked RoidNet apps only (factory_apps.json).
Play: every listing locale title/short/full lengths.
Apple: every version localization description/keywords/promotional lengths,
split live (READY_FOR_SALE) vs editable/other states.
Read-only. External/client excluded. Hard stop on 429."""
import base64, json, os, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

EXCLUDE = {"ttccoatings", "wassel.delivery.order", "wassel.delivery.order.admin"}
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
PLAY_FLOOR = 2000
APPLE_FLOOR = 1500


def worked():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    return [(s, p) for s, p in data["apps"]
            if p.startswith("com.roidnet.") and s not in EXCLUDE]


def play_audit(apps):
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    s = AuthorizedSession(creds)
    PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
    rows, missing = [], []
    for slug, pkg in apps:
        r = s.request("POST", f"{PB}/{pkg}/edits", json={}, timeout=60)
        if r.status_code == 429:
            print("HARD STOP play 429", flush=True); raise SystemExit(2)
        if r.status_code != 200:
            missing.append({"slug": slug, "package": pkg, "status": r.status_code})
            print("PLAY_NO_RECORD", slug, r.status_code, flush=True)
            continue
        eid = r.json()["id"]
        r = s.request("GET", f"{PB}/{pkg}/edits/{eid}/listings", timeout=60)
        if r.status_code == 429:
            print("HARD STOP play 429", flush=True); raise SystemExit(2)
        for x in (r.json().get("listings") or []):
            full = x.get("fullDescription") or ""
            rows.append({"slug": slug, "package": pkg, "locale": x.get("language"),
                         "title_len": len(x.get("title") or ""),
                         "short_len": len(x.get("shortDescription") or ""),
                         "full_len": len(full),
                         "title": x.get("title"), "short": x.get("shortDescription"), "full": full})
        s.request("DELETE", f"{PB}/{pkg}/edits/{eid}", timeout=60)
    return rows, missing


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

    def call(self, path):
        url = path if path.startswith("http") else "https://api.appstoreconnect.apple.com" + path
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {self._token()}", "Accept": "application/json"})
        self.calls += 1
        time.sleep(0.12)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, json.loads(resp.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print("HARD STOP asc 429", flush=True); raise SystemExit(2)
            try:
                return e.code, json.loads(e.read().decode() or "{}")
            except Exception:
                return e.code, {}

    def get_all(self, path, cap=500):
        items, url = [], path
        while url and len(items) < cap:
            st, d = self.call(url)
            if st >= 400:
                return st, items
            items += d.get("data") or []
            url = (d.get("links") or {}).get("next")
        return 200, items


def apple_audit(apps):
    asc = ASC()
    by_pkg = {p: s for s, p in apps}
    st, all_apps = asc.get_all("/v1/apps?limit=200&fields[apps]=name,bundleId,primaryLocale")
    matched, external = {}, 0
    for a in all_apps:
        bid = (a.get("attributes") or {}).get("bundleId")
        if bid in by_pkg:
            matched[bid] = a
        else:
            external += 1
    print("ASC_APPS_TOTAL", len(all_apps), "MATCHED_WORKED", len(matched),
          "EXTERNAL_EXCLUDED", external, flush=True)
    rows = []
    for slug, pkg in apps:
        a = matched.get(pkg)
        if not a:
            print("APPLE_NO_RECORD", slug, flush=True)
            continue
        st, vers = asc.get_all(
            f"/v1/apps/{a['id']}/appStoreVersions?limit=10&filter[platform]=IOS"
            "&fields[appStoreVersions]=versionString,appStoreState,releaseType")
        for v in vers:
            va = v.get("attributes") or {}
            st, locs = asc.get_all(
                f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50"
                "&fields[appStoreVersionLocalizations]=locale,description,keywords,promotionalText,whatsNew")
            for x in locs:
                xa = x.get("attributes") or {}
                rows.append({"slug": slug, "package": pkg, "app_id": a["id"],
                             "version": va.get("versionString"),
                             "state": va.get("appStoreState"),
                             "locale": xa.get("locale"),
                             "desc_len": len(xa.get("description") or ""),
                             "keywords_len": len(xa.get("keywords") or ""),
                             "promo_len": len(xa.get("promotionalText") or ""), "description": xa.get("description"), "keywords": xa.get("keywords"), "promo": xa.get("promotionalText")})
    print("ASC_CALLS", asc.calls, flush=True)
    return rows


def main():
    apps = worked()
    print("WORKED_APPS", len(apps), flush=True)
    play, play_missing = play_audit(apps)
    apple = apple_audit(apps)
    report = {"worked": len(apps), "play": play, "play_missing": play_missing,
              "apple": apple}
    Path("seo-desc-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))

    def bucket(n, floor):
        return "<700" if n < 700 else "700-1499" if n < 1500 else \
               "1500-1999" if n < 2000 else "2000-2999" if n < 3000 else "3000+"
    lines = [f"# SEO description audit", f"worked={len(apps)} "
             f"play_listings={len(play)} play_missing={len(play_missing)} "
             f"apple_localizations={len(apple)}"]
    lines.append("PLAY full_len buckets " + json.dumps(
        dict(Counter(bucket(r['full_len'], PLAY_FLOOR) for r in play))))
    live = [r for r in apple if r["state"] == "READY_FOR_SALE"]
    edit = [r for r in apple if r["state"] != "READY_FOR_SALE"]
    lines.append("APPLE live desc buckets " + json.dumps(
        dict(Counter(bucket(r['desc_len'], APPLE_FLOOR) for r in live))))
    lines.append("APPLE nonlive desc buckets " + json.dumps(
        dict(Counter(bucket(r['desc_len'], APPLE_FLOOR) for r in edit))))
    lines.append("\n## Play below 2000 (slug locale full_len short_len title)")
    for r in sorted([r for r in play if r["full_len"] < PLAY_FLOOR],
                    key=lambda r: r["full_len"]):
        lines.append(f"{r['slug']} {r['locale']} {r['full_len']} {r['short_len']} {r['title']}")
    lines.append("\n## Apple live below 1500")
    for r in sorted([r for r in live if r["desc_len"] < APPLE_FLOOR],
                    key=lambda r: r["desc_len"]):
        lines.append(f"{r['slug']} {r['version']} {r['state']} {r['locale']} "
                     f"desc={r['desc_len']} kw={r['keywords_len']} promo={r['promo_len']}")
    lines.append("\n## Apple non-live below 1500")
    for r in sorted([r for r in edit if r["desc_len"] < APPLE_FLOOR],
                    key=lambda r: r["desc_len"]):
        lines.append(f"{r['slug']} {r['version']} {r['state']} {r['locale']} "
                     f"desc={r['desc_len']} kw={r['keywords_len']} promo={r['promo_len']}")
    lines.append("\n## Apple keywords below 90 (live)")
    for r in sorted([r for r in live if r["keywords_len"] < 90],
                    key=lambda r: r["keywords_len"]):
        lines.append(f"{r['slug']} {r['locale']} kw={r['keywords_len']}")
    md = "\n".join(lines)
    Path("seo-desc-report.md").write_text(md)
    print(md[:55000])


if __name__ == "__main__":
    main()
