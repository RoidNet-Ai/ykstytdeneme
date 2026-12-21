#!/usr/bin/env python3
"""Apple automatic-release rule (Muhammad 2026-12-21): never MANUAL.

Worked RoidNet apps only (bundle com.roidnet.* AND in
.github/factory_apps.json). External/client apps are counted as excluded
and never read further or touched. Official ASC API only.
- Versions WAITING_FOR_REVIEW / IN_REVIEW / PREPARE_FOR_SUBMISSION with
  releaseType MANUAL -> PATCH to AFTER_APPROVAL, independent read-back.
- Versions PENDING_DEVELOPER_RELEASE (already approved) -> release now via
  appStoreVersionReleaseRequests, independent read-back.
Nothing else is changed: no submit/withdraw/metadata/images/products.
Hard stop on HTTP 429. Secrets from CI env only, never printed.
"""
import argparse, base64, json, os, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE = "https://api.appstoreconnect.apple.com"
CONVERT_STATES = {"WAITING_FOR_REVIEW", "IN_REVIEW", "PREPARE_FOR_SUBMISSION"}
RELEASE_STATE = "PENDING_DEVELOPER_RELEASE"


class RateLimited(Exception):
    pass


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class ASC:
    def __init__(self):
        self.token = None
        self.token_at = 0
        self.calls = 0
        self.statuses = Counter()

    def _token(self):
        if self.token and time.time() - self.token_at < 600:
            return self.token
        key = os.environ.get("ASC_KEY_P8") or ""
        if not key:
            raise SystemExit("ASC_KEY_P8 absent")
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, utils
        pem = key if "BEGIN" in key else (
            "-----BEGIN PRIVATE KEY-----\n" + key + "\n-----END PRIVATE KEY-----")
        priv = serialization.load_pem_private_key(pem.encode(), None)
        now = int(time.time())
        head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID, "typ": "JWT"}).encode())
        pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now, "exp": now + 900,
                               "aud": "appstoreconnect-v1"}).encode())
        der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
        r, s = utils.decode_dss_signature(der)
        self.token = f"{head}.{pay}.{b64u(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"
        self.token_at = time.time()
        return self.token

    def call(self, method, path, body=None):
        url = path if path.startswith("http") else BASE + path
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self._token()}",
            "Accept": "application/json", "Content-Type": "application/json"})
        self.calls += 1
        time.sleep(0.12)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8", "replace")
                self.statuses[resp.status] += 1
                return resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            self.statuses[e.code] += 1
            if e.code == 429:
                raise RateLimited(f"429 on {method} {path.split('?')[0]}")
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, {"raw": raw[:300]}
        except Exception as e:
            self.statuses[0] += 1
            return 0, {"error": type(e).__name__}

    def get_all(self, path, cap=400):
        items, url = [], path
        while url and len(items) < cap:
            st, d = self.call("GET", url)
            if st >= 400 or not isinstance(d, dict):
                return st, items, d
            items += d.get("data") or []
            url = (d.get("links") or {}).get("next")
        return 200, items, {}


def err_text(d):
    if isinstance(d, dict):
        errs = d.get("errors") or []
        if errs:
            return "; ".join(
                f"{e.get('status')} {e.get('code')} {e.get('title')}: {e.get('detail')}"
                for e in errs)[:500]
        return str(d)[:300]
    return str(d)[:300]


def read_version(asc, vid):
    st, d = asc.call("GET", f"/v1/appStoreVersions/{vid}"
                            "?fields[appStoreVersions]=versionString,appStoreState,releaseType")
    va = ((d.get("data") or {}).get("attributes") or {}) if isinstance(d, dict) else {}
    return st, va


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["audit", "apply"], required=True)
    ap.add_argument("--slugs", default="")
    opts = ap.parse_args()
    data = json.loads(Path(".github/factory_apps.json").read_text())
    apps = [(s, p) for s, p in data.get("apps", []) if p.startswith("com.roidnet.")]
    if opts.slugs.strip():
        wanted = [s.strip() for s in opts.slugs.split(",") if s.strip()]
        known = {s for s, _ in apps}
        unknown = [s for s in wanted if s not in known]
        if unknown:
            print(f"unknown/non-worked slugs refused: {unknown}")
            return 1
        apps = [(s, p) for s, p in apps if s in wanted]
    worked = {pkg: slug for slug, pkg in apps}
    asc = ASC()
    records, excluded, partial = [], 0, False
    try:
        st, all_apps, d = asc.get_all(
            "/v1/apps?limit=200&fields[apps]=bundleId,name")
        if st >= 400:
            print(f"apps list failed {st} {err_text(d)}")
            return 1
        by_bundle = {}
        for a in all_apps:
            bundle = (a.get("attributes") or {}).get("bundleId")
            if bundle in worked:
                by_bundle[bundle] = a
            else:
                excluded += 1
        print(f"worked={len(apps)} apple_total={len(all_apps)} excluded={excluded}")
        for slug, pkg in apps:
            app = by_bundle.get(pkg)
            rec = {"slug": slug, "package": pkg, "exists": bool(app), "versions": []}
            if app:
                rec["app_id"] = app["id"]
                st, versions, d = asc.get_all(
                    f"/v1/apps/{app['id']}/appStoreVersions?limit=10&filter[platform]=IOS"
                    "&fields[appStoreVersions]=versionString,appStoreState,releaseType,createdDate")
                if st >= 400:
                    rec["versions_error"] = f"{st} {err_text(d)}"
                for v in versions:
                    va = v.get("attributes") or {}
                    entry = {"id": v["id"], "version": va.get("versionString"),
                             "state_before": va.get("appStoreState"),
                             "release_before": va.get("releaseType"),
                             "action": "none", "ok": None, "detail": ""}
                    state, rel = entry["state_before"], entry["release_before"]
                    if opts.mode == "apply" and state == RELEASE_STATE:
                        st2, d2 = asc.call("POST", "/v1/appStoreVersionReleaseRequests", {
                            "data": {"type": "appStoreVersionReleaseRequests",
                                     "relationships": {"appStoreVersion": {
                                         "data": {"type": "appStoreVersions",
                                                  "id": v["id"]}}}}})
                        entry["action"] = "release_now"
                        if st2 < 400:
                            time.sleep(2)
                            _, va2 = read_version(asc, v["id"])
                            entry["state_after"] = va2.get("appStoreState")
                            entry["release_after"] = va2.get("releaseType")
                            entry["ok"] = entry["state_after"] in (
                                "READY_FOR_SALE", "PROCESSING_FOR_APP_STORE",
                                "PENDING_APPLE_RELEASE")
                            entry["detail"] = f"release_status={st2}"
                        else:
                            entry["ok"] = False
                            entry["detail"] = f"release_status={st2} {err_text(d2)}"
                    elif opts.mode == "apply" and state in CONVERT_STATES and rel == "MANUAL":
                        st2, d2 = asc.call("PATCH", f"/v1/appStoreVersions/{v['id']}", {
                            "data": {"type": "appStoreVersions", "id": v["id"],
                                     "attributes": {"releaseType": "AFTER_APPROVAL"}}})
                        entry["action"] = "convert_after_approval"
                        if st2 < 400:
                            _, va2 = read_version(asc, v["id"])
                            entry["state_after"] = va2.get("appStoreState")
                            entry["release_after"] = va2.get("releaseType")
                            entry["ok"] = entry["release_after"] == "AFTER_APPROVAL"
                            entry["detail"] = f"patch_status={st2}"
                        else:
                            entry["ok"] = False
                            entry["detail"] = f"patch_status={st2} {err_text(d2)}"
                    rec["versions"].append(entry)
            records.append(rec)
            interesting = [e for e in rec["versions"] if e["state_before"] in
                           CONVERT_STATES | {RELEASE_STATE} or e["release_before"] == "MANUAL"]
            for e in interesting:
                print(f"{slug} v{e['version']} state={e['state_before']} "
                      f"release={e['release_before']} action={e['action']} ok={e['ok']} "
                      f"after_state={e.get('state_after')} after_release={e.get('release_after')} "
                      f"{e['detail']}", flush=True)
            if not interesting:
                print(f"{slug}: exists={rec['exists']} nothing_to_convert", flush=True)
    except RateLimited as e:
        partial = True
        print(f"HARD STOP 429: {e}; partial records={len(records)}")
    flat = [dict(slug=r["slug"], **e) for r in records for e in r["versions"]]
    summary = {
        "mode": opts.mode, "partial_429": partial, "excluded_external": excluded,
        "converted_ok": [f"{e['slug']} v{e['version']}" for e in flat
                         if e["action"] == "convert_after_approval" and e["ok"]],
        "converted_failed": [f"{e['slug']} v{e['version']} {e['detail']}" for e in flat
                             if e["action"] == "convert_after_approval" and not e["ok"]],
        "released_ok": [f"{e['slug']} v{e['version']} -> {e.get('state_after')}" for e in flat
                        if e["action"] == "release_now" and e["ok"]],
        "released_failed": [f"{e['slug']} v{e['version']} {e['detail']}" for e in flat
                            if e["action"] == "release_now" and not e["ok"]],
        "manual_in_scope_before": [f"{e['slug']} v{e['version']} {e['state_before']}"
                                   for e in flat if e["release_before"] == "MANUAL"
                                   and e["state_before"] in CONVERT_STATES | {RELEASE_STATE}],
        "manual_other_states": [f"{e['slug']} v{e['version']} {e['state_before']}"
                                for e in flat if e["release_before"] == "MANUAL"
                                and e["state_before"] not in CONVERT_STATES | {RELEASE_STATE}],
        "calls": asc.calls, "statuses": dict(asc.statuses),
    }
    Path("apple-release-auto-report.json").write_text(
        json.dumps({"summary": summary, "apps": records}, ensure_ascii=False, indent=1))
    lines = [f"# Apple automatic release {opts.mode}", "", "```json",
             json.dumps(summary, ensure_ascii=False, indent=1), "```"]
    Path("apple-release-auto-report.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 2 if partial else 0


if __name__ == "__main__":
    raise SystemExit(main())
