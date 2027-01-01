"""Read one app's RevenueCat project, offerings, packages and product ids.

Read-only: every call is a GET. Nothing is created, changed or deleted.

    python3 tools/rc_offering_probe.py com.roidnet.agecalculator.hijri
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = "https://api.revenuecat.com/v2"
KEY = os.environ.get("REVENUECAT_DEV_KEY", "")


def get(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"Authorization": "Bearer " + KEY, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        raise SystemExit("GET %s -> %s %s" % (path, e.code, body))


def page_all(path):
    """Follow RevenueCat v2 cursor pagination."""
    out, sep = [], "&" if "?" in path else "?"
    after = None
    while True:
        chunk = get(path + ("" if after is None else sep + "starting_after=" + after))
        batch = chunk.get("items") or []
        out.extend(batch)
        after = chunk.get("next_page")
        if not after or not batch:
            return out


def main():
    if not KEY:
        raise SystemExit("REVENUECAT_DEV_KEY is empty")
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    if not wanted:
        raise SystemExit("usage: rc_offering_probe.py <bundle-id>")

    projects = page_all("/projects?limit=100")
    print("projects: %d" % len(projects))
    if wanted == "--inventory":
        for project in projects:
            pid = project.get("id")
            apps = page_all("/projects/%s/apps?limit=100" % pid)
            products = page_all("/projects/%s/products?limit=100" % pid)
            ents = page_all("/projects/%s/entitlements?limit=100" % pid)
        for e in ents:
            eprods = page_all("/projects/%s/entitlements/%s/products?limit=100" % (pid, e.get("id")))
            flat = []
            for row in eprods:
                pr = row.get("product") or {}
                flat.append("%s(%s)" % (pr.get("store_identifier"), pr.get("id")))
            print("  entitlement: %s id=%s lookup=%s products=%s" % (
                e.get("display_name"), e.get("id"), e.get("lookup_key"), flat))
        offerings = page_all("/projects/%s/offerings?limit=100" % pid)
            print("INV %s (%s) apps=[%s] products=%d offerings=%d" % (
                project.get("name"), pid,
                ", ".join("%s:%s" % (a.get("type"), a.get("name")) for a in apps),
                len(products), len(offerings)))
        return
    for project in projects:
        pid = project.get("id")
        products = page_all("/projects/%s/products?limit=100" % pid)
        hits = [p for p in products
                if wanted in str(p.get("store_identifier") or "") or wanted in str(p.get("display_name") or "")]
        if wanted.startswith("proj"):
            hits = products if pid == wanted else []
        if not hits:
            continue
        print("\nproject: %s (%s)" % (project.get("name"), pid))
        apps = page_all("/projects/%s/apps?limit=100" % pid)
        for a in apps:
            print("  app: type=%s id=%s name=%s" % (a.get("type"), a.get("id"), a.get("name")))
        print("  products (%d total, %d match):" % (len(products), len(hits)))
        for p in products:
            print("    id=%s store_id=%s type=%s state=%s" % (
                p.get("id"), p.get("store_identifier"), p.get("type"), p.get("state")))
        by_id = {p.get("id"): p for p in products}
        offerings = page_all("/projects/%s/offerings?limit=100" % pid)
        for o in offerings:
            print("  offering: name=%s id=%s current=%s" % (
                o.get("display_name"), o.get("id"), o.get("is_current")))
            packages = page_all("/projects/%s/offerings/%s/packages?limit=100" % (pid, o.get("id")))
            for pack in packages:
                prods = pack.get("products") or []
                ids = [pr.get("product_id") for pr in prods]
                print("    package %s id=%s products=%s store_ids=%s" % (
                    pack.get("display_name"), pack.get("id"), ids,
                    [by_id.get(i, {}).get("store_identifier") for i in ids]))
                detail = get("/projects/%s/packages/%s" % (pid, pack.get("id")))
                print("      package detail: %s" % json.dumps(
                    {k: v for k, v in detail.items() if k != "object"}, sort_keys=True)[:600])
                dpk = page_all("/projects/%s/packages/%s/products?limit=100" % (pid, pack.get("id")))
                print("      package products raw: %s" % json.dumps(dpk, sort_keys=True)[:900])
            odetail = get("/projects/%s/offerings/%s" % (pid, o.get("id")))
            print("  offering detail: %s" % json.dumps(
                {k: v for k, v in odetail.items() if k != "object"}, sort_keys=True)[:600])
        return
    print("\nno RevenueCat product in any project matches %s" % wanted)


if __name__ == "__main__":
    main()
