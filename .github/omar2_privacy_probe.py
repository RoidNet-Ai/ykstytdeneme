"""Compliance step 1: does every published app have a real, reachable privacy policy?

Reads the public Play listing for each package, takes the privacy policy link,
then fetches that link and records its status. Read-only, no secrets.
"""
import json, re, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (compatible; RoidNetAudit/1.0)"}


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(400000).decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", url
    except Exception:
        return 0, "", url


pkgs = [p.strip() for p in open(".github/omar2_reviews_apps.txt").read().split() if p.strip()]
names = {}
try:
    names = json.load(open(".github/omar2_reviews_names.json"))
except Exception:
    pass

out = []
for i, pkg in enumerate(pkgs):
    st, html, _ = fetch("https://play.google.com/store/apps/details?id=" + urllib.parse.quote(pkg) + "&hl=en&gl=US")
    pol = None
    links = [l.replace("&amp;", "&") for l in re.findall(r'href="(https?://[^"]+)"', html)]
    external = [l for l in links if not re.search(
        r'^https?://([a-z0-9-]+\.)*(google|gstatic|youtube|googleusercontent|ggpht|android)\.com', l)]
    pol = next((l for l in external if 'privac' in l.lower() or 'policy' in l.lower()), None)
    if not pol and external:
        pol = external[0]
    pst, body, final = 0, "", ""
    if pol:
        pst, body, final = fetch(pol)
    out.append(dict(package=pkg, name=names.get(pkg) or pkg, listing_status=st,
                    policy_url=pol, policy_status=pst, policy_final=final,
                    parked=bool(body and ("domain is for sale" in body.lower() or "buy this domain" in body.lower())),
                    empty=bool(pol and pst == 200 and len(body.strip()) < 400)))
    if i % 10 == 0:
        print("PRIVACY", i + 1, "/", len(pkgs), flush=True)

missing = [o for o in out if not o["policy_url"]]
dead = [o for o in out if o["policy_url"] and o["policy_status"] != 200]
parked = [o for o in out if o["parked"]]
empty = [o for o in out if o["empty"]]
summary = dict(apps=len(out), listing_failed=sum(1 for o in out if o["listing_status"] != 200),
               no_policy_link=len(missing), dead_link=len(dead), parked=len(parked), thin_page=len(empty))
print("PRIVACY_SUMMARY", json.dumps(summary, ensure_ascii=False))
json.dump(dict(summary=summary, apps=out), open("privacy.json", "w"), ensure_ascii=False, indent=1)
