"""Release state per package from the Play Developer API, read-only.

For each package in .github/omar2_release_404.txt it reads every track and its
releases, plus whether the package is visible to our service account at all.
Prints one JSON line per package: no money, no secrets.
"""
import json, os, sys, urllib.parse, urllib.request

def token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    info = json.loads(os.environ["PLAY_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq())
    return {"Authorization": "Bearer " + creds.token}

def call(method, url, H, body=None):
    data = json.dumps(body).encode() if body is not None else None
    hdrs = dict(H)
    if body is not None:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"error": repr(e)[:80]}

def main():
    H = token()
    pkgs = [p.strip() for p in open(".github/omar2_release_404.txt").read().split() if p.strip()]
    out = []
    for pkg in pkgs:
        base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
        s_subs, _ = call("GET", base + "/subscriptions?pageSize=1", H)
        s_otp, _ = call("GET", base + "/oneTimeProducts?pageSize=1", H)
        visible = not (s_subs == 404 and s_otp == 404)
        rec = dict(package=pkg, visible_to_service_account=visible, subs_status=s_subs, otp_status=s_otp, tracks=[])
        se, edit = call("POST", base + "/edits", H, {})
        if se != 200:
            se, edit = call("POST", base + "/edits?latencyTolerance=latencySensitive", H, {})
        rec["edit_status"] = se
        eid = (edit or {}).get("id") if se == 200 else None
        if eid:
            try:
                st, tracks = call("GET", f"{base}/edits/{eid}/tracks", H)
                rec["tracks_status"] = st
                for tr in ((tracks or {}).get("tracks") or []):
                    for rel in (tr.get("releases") or []):
                        rec["tracks"].append(dict(track=tr.get("track"), name=tr.get("track") if not tr.get("formFactor") else tr.get("track"),
                                                  status=rel.get("status"), user_fraction=rel.get("userFraction"),
                                                  version_codes=rel.get("versionCodes"),
                                                  release_notes=(rel.get("releaseNotes") or [{}])[0].get("text", "")[:200] if rel.get("releaseNotes") else ""))
            finally:
                call("DELETE", f"{base}/edits/{eid}", H)
        out.append(rec)
        print("RELEASE_STATE " + json.dumps(rec, ensure_ascii=False), flush=True)
    json.dump(out, open("release_state.json", "w"), ensure_ascii=False, indent=1)
    print("RELEASE_SUMMARY " + json.dumps(dict(
        apps=len(out), not_visible=sum(1 for r in out if not r["visible_to_service_account"]),
        production_completed=sum(1 for r in out for t in r["tracks"] if t["track"] == "production" and t["status"] == "completed"),
        production_draft=sum(1 for r in out for t in r["tracks"] if t["track"] == "production" and t["status"] == "draft"),
        production_halted=sum(1 for r in out for t in r["tracks"] if t["track"] == "production" and t["status"] == "halted"),
        no_production=sum(1 for r in out if not any(t["track"] == "production" for t in r["tracks"]))), ensure_ascii=False))

if __name__ == "__main__":
    main()
