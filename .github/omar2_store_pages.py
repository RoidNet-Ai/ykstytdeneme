"""Store-page status that can be defended.

One 404 from a burst of requests is not evidence. Each package is requested
three times, spaced out over at least fifteen minutes, with a pause between
packages. A package counts as gone only when every attempt answered 404.
Every attempt is recorded with its time and status.
"""
import json, time, urllib.error, urllib.parse, urllib.request

PKG_FILE = ".github/omar2_store_pages.txt"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
ATTEMPTS = 3
GAP_BETWEEN_PASSES = 480      # seconds; 3 passes => >= 16 minutes spread
GAP_BETWEEN_PACKAGES = 2.5    # seconds

def status_of(pkg, locale="en&gl=US"):
    url = f"https://play.google.com/store/apps/details?id={urllib.parse.quote(pkg)}&hl={locale}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0

def main():
    pkgs = [p.strip() for p in open(PKG_FILE).read().split() if p.strip()]
    rec = {p: {"attempts": []} for p in pkgs}
    started = time.time()
    for attempt in range(ATTEMPTS):
        if attempt:
            target = started + attempt * GAP_BETWEEN_PASSES
            while time.time() < target:
                time.sleep(min(30, target - time.time()))
        for i, pkg in enumerate(pkgs):
            st = status_of(pkg)
            rec[pkg]["attempts"].append(dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), status=st,
                                             locale="en/US", pass_no=attempt + 1))
            time.sleep(GAP_BETWEEN_PACKAGES)
        done = sum(1 for p in pkgs if rec[p]["attempts"][-1]["status"] == 404)
        print(f"PASS {attempt+1}/{ATTEMPTS} done · 404 in this pass {done}/{len(pkgs)} · "
              f"elapsed {int(time.time()-started)}s", flush=True)
    for p in pkgs:
        sts = [a["status"] for a in rec[p]["attempts"]]
        if all(s == 404 for s in sts):
            rec[p]["verdict"] = "gone"
        elif any(s == 200 for s in sts):
            rec[p]["verdict"] = "live"
        else:
            rec[p]["verdict"] = "unknown"
    summary = dict(apps=len(pkgs),
                   gone=sum(1 for p in pkgs if rec[p]["verdict"] == "gone"),
                   live=sum(1 for p in pkgs if rec[p]["verdict"] == "live"),
                   unknown=sum(1 for p in pkgs if rec[p]["verdict"] == "unknown"),
                   passes=ATTEMPTS, gap_seconds=GAP_BETWEEN_PASSES,
                   spread_minutes=round((time.time() - started) / 60, 1),
                   checked_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
    print("STORE_PAGES_SUMMARY " + json.dumps(summary, ensure_ascii=False), flush=True)
    for p in pkgs:
        print("STORE_PAGE " + json.dumps(dict(package=p, **rec[p]), ensure_ascii=False), flush=True)
    json.dump(dict(summary=summary, apps=rec), open("store_pages.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
