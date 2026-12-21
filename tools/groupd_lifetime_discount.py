import sys
sys.path.insert(0,"tools")
import fleet_products_resume as F
APPS5=["asvabprep","ielts","nclexrn","realestateprep","satprep"]
mode=sys.argv[1] if len(sys.argv)>1 else "state"
ptoken=F.play_token()
for app in APPS5:
    pkg=f"com.roidnet.{app}"; target=F.APPS[app]["targets"]["pro_lifetime_discount"] if "prices" in F.APPS[app] else None
    if target is None:
        # APPS structure fallback: search nested
        def find(o):
            if isinstance(o,dict):
                if "pro_lifetime_discount" in o and isinstance(o["pro_lifetime_discount"],(int,float)): return o["pro_lifetime_discount"]
                for v in o.values():
                    r=find(v)
                    if r: return r
        target=find(F.APPS[app])
    play=F.Play(ptoken,pkg); subs,otps=play.read()
    pid=F.play_pid(pkg,"pro_lifetime_discount")
    us,_=play.us_price(subs,otps,"pro_lifetime_discount")
    F.log("BEFORE",pkg,pid,"exists",pid in otps,"us",F.fmt(us),"target",target)
    if mode=="apply" and pid not in otps:
        play.ensure_otp(app,"pro_lifetime_discount",float(target),otps,False)
        subs,otps=play.read(); us,_=play.us_price(subs,otps,"pro_lifetime_discount")
        states=[po.get("state") for po in otps.get(pid,{}).get("purchaseOptions",[])]
        langs=sorted(l.get("languageCode") for l in otps.get(pid,{}).get("listings",[]))
        F.log("AFTER",pkg,pid,"exists",pid in otps,"us",F.fmt(us),"states",states,"langs",langs)
F.log("RESULT done",mode)
