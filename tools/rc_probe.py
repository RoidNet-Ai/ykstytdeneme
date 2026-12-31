import os, requests, json
H={"Authorization":"Bearer "+os.environ["REVENUECAT_DEV_KEY"]}
for slug,proj in [("giftplanner","proja30411c0"),("coparenting","proj171c7585"),("citation","proj36a263d5"),("kneerehab","projf01ba7df")]:
 r=requests.get(f"https://api.revenuecat.com/v2/projects/{proj}/apps?limit=20",headers=H,timeout=60)
 for a in r.json().get("items",[]):
  print(slug,a["id"],a["type"],list(a.keys()))
  for sub in ["app_store","play_store"]:
   if a.get(sub): print(" ",sub,list(a[sub].keys()))
  r2=requests.get(f"https://api.revenuecat.com/v2/projects/{proj}/apps/{a['id']}",headers=H,timeout=60)
  d=r2.json(); print(" detail",r2.status_code,list(d.keys()))
  for sub in ["app_store","play_store"]:
   if d.get(sub): print("  ",sub,{k:(str(v)[:12]+"...len"+str(len(str(v)))) if "key" in k else v for k,v in d[sub].items()})
  r3=requests.get(f"https://api.revenuecat.com/v2/projects/{proj}/apps/{a['id']}/public_api_keys",headers=H,timeout=60)
  print(" public_api_keys",r3.status_code,r3.text[:300])
