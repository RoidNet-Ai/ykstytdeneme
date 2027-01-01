"""Read one app's RevenueCat apps, offerings, packages and product ids.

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
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:400]
        raise SystemExit("GET %s -> %s %s" % (path, e.code, body))


def items(page):
    return page.get("items") or []


def main():
    if not KEY:
        raise SystemExit("REVENUECAT_DEV_KEY is empty")
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    if not wanted:
        raise SystemExit("usage: rc_offering_probe.py <bundle-id>")

    projects = items(get("/projects"))
    print("projects: %d" % len(projects))
    inventory = []
    for project in projects:
        pid = project.get("id")
        apps = items(get("/projects/%s/apps" % pid))
        ids = set()
        for a in apps:
            for k, v in a.items():
                if isinstance(v, str) and ("." in v or k in ("bundle_id", "package_name")):
                    ids.add(v)
        inventory.append((project.get("name"), pid, sorted(ids), apps))
        if wanted not in ids:
            continue
        print("\nproject: %s (%s)" % (project.get("name"), pid))
        for a in apps:
            print("  app: type=%s bundle=%s name=%s" % (
                a.get("type"), a.get("bundle_id") or a.get("package_name"), a.get("name")))
        products = items(get("/projects/%s/products" % pid))
        by_id = {p.get("id"): p for p in products}
        print("  products: %d" % len(products))
        for p in products:
            print("    %s  store_id=%s  type=%s" % (
                p.get("id"), p.get("store_identifier"), p.get("type")))
        offerings = items(get("/projects/%s/offerings" % pid))
        for o in offerings:
            print("  offering: %s (%s) current=%s" % (
                o.get("display_name"), o.get("id"), o.get("is_current")))
            packages = items(get("/projects/%s/offerings/%s/packages" % (pid, o.get("id"))))
            for pack in packages:
                prods = pack.get("products") or []
                ids = [pr.get("product_id") for pr in prods]
                store = [by_id.get(i, {}).get("store_identifier") for i in ids]
                print("    package %s (%s): products=%s store_ids=%s" % (
                    pack.get("display_name"), pack.get("id"), ids, store))
        return
    print("\nno project holds %s; inventory follows" % wanted)
    for name, pid, ids, apps in inventory:
        print("project: %s (%s) ids=%s" % (name, pid, ids))
        for a in apps:
            slim = {k: v for k, v in a.items() if isinstance(v, (str, int, bool)) and k != "project_id"}
            print("   app: %s" % json.dumps(slim, sort_keys=True))


if __name__ == "__main__":
    main()
