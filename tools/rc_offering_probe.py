"""Read one app's RevenueCat project: apps, products, entitlements, offerings.

Read-only: every call is a GET. Nothing is created, changed or deleted.

    python3 tools/rc_offering_probe.py projfff83319
    python3 tools/rc_offering_probe.py --inventory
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
    out, sep, after = [], "&" if "?" in path else "?", None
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
        raise SystemExit("usage: rc_offering_probe.py <project-id|--inventory>")

    projects = page_all("/projects?limit=100")
    print("projects: %d" % len(projects))

    if wanted == "--inventory":
        for project in projects:
            pid = project.get("id")
            apps = page_all("/projects/%s/apps?limit=100" % pid)
            products = page_all("/projects/%s/products?limit=100" % pid)
            offerings = page_all("/projects/%s/offerings?limit=100" % pid)
            print("INV %s (%s) apps=[%s] products=%d offerings=%d" % (
                project.get("name"), pid,
                ", ".join("%s:%s" % (a.get("type"), a.get("name")) for a in apps),
                len(products), len(offerings)))
        return

    for project in projects:
        pid = project.get("id")
        if wanted.startswith("proj"):
            if pid != wanted:
                continue
        products = page_all("/projects/%s/products?limit=100" % pid)
        if not wanted.startswith("proj"):
            if not any(wanted in str(p.get("store_identifier") or "") for p in products):
                continue
        print("\nproject: %s (%s)" % (project.get("name"), pid))
        for a in page_all("/projects/%s/apps?limit=100" % pid):
            print("  app: type=%s id=%s name=%s" % (a.get("type"), a.get("id"), a.get("name")))
        print("  products: %d" % len(products))
        for p in products:
            print("    id=%s store_id=%s type=%s state=%s one_time=%s" % (
                p.get("id"), p.get("store_identifier"), p.get("type"), p.get("state"),
                json.dumps(p.get("one_time"))))
        for e in page_all("/projects/%s/entitlements?limit=100" % pid):
            rows = page_all("/projects/%s/entitlements/%s/products?limit=100" % (pid, e.get("id")))
            flat = []
            for row in rows:
                pr = row.get("product") or {}
                flat.append("%s(%s)" % (pr.get("store_identifier"), pr.get("id")))
            print("  entitlement: %s id=%s lookup=%s products=%s" % (
                e.get("display_name"), e.get("id"), e.get("lookup_key"), flat))
        for o in page_all("/projects/%s/offerings?limit=100" % pid):
            print("  offering: name=%s id=%s current=%s state=%s" % (
                o.get("display_name"), o.get("id"), o.get("is_current"), o.get("state")))
            for pack in page_all("/projects/%s/offerings/%s/packages?limit=100" % (pid, o.get("id"))):
                print("    package %s id=%s lookup=%s position=%s" % (
                    pack.get("display_name"), pack.get("id"), pack.get("lookup_key"), pack.get("position")))
                rows = page_all("/projects/%s/packages/%s/products?limit=100" % (pid, pack.get("id")))
                for row in rows:
                    pr = row.get("product") or {}
                    print("      product %s store_id=%s type=%s app=%s eligibility=%s" % (
                        pr.get("id"), pr.get("store_identifier"), pr.get("type"),
                        pr.get("app_id"), row.get("eligibility_criteria")))
        return
    print("\nnothing matched %s" % wanted)


if __name__ == "__main__":
    main()
