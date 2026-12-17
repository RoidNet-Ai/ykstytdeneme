import os, json, time, hashlib, re, traceback
import requests
OUT="audit-out"; os.makedirs(OUT+"/images",exist_ok=True)
R={"errors":[]}
def save():
    json.dump(R,open(OUT+"/audit.json","w"),ensure_ascii=False,indent=1)
def sect(name,fn):
    try:
        R[name]=fn(); print("OK",name,flush=True)
    except Exception as e:
        R["errors"].append({"section":name,"error":str(e)[:500],"tb":traceback.format_exc()[-800:]})
        print("ERR",name,e,flush=True)
    save()
def dl(url,name):
    try:
        r=requests.get(url,timeout=60); 
        if r.status_code!=200: return {"file":name,"status":r.status_code}
        p=OUT+"/images/"+name; open(p,"wb").write(r.content)
        info={"file":name,"bytes":len(r.content),"sha256":hashlib.sha256(r.content).hexdigest()}
        try:
            from PIL import Image; im=Image.open(p); info["size"]=im.size; info["mode"]=im.mode
        except Exception as e: info["pil_error"]=str(e)
        return info
    except Exception as e: return {"file":name,"error":str(e)}

# ---------- Google Play ----------
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
sa=json.loads(os.environ["PLAY_SA_JSON"])
creds=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H={"Authorization":"Bearer "+creds.token}
PKG="com.roidnet.phonewallpaper"
PB=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
def play(method,url,**kw):
    r=requests.request(method,url,headers=H,timeout=60,**kw)
    try: d=r.json()
    except: d={"raw":r.text[:1000]}
    return r.status_code,d
def play_main():
    out={}
    st,edit=play("POST",PB+"/edits"); out["edit_insert"]=st; eid=edit.get("id")
    if not eid: out["edit_error"]=edit; return out
    try:
        for key,path in [("details","details"),("listings","listings"),("tracks","tracks"),("bundles","bundles"),("apks","apks")]:
            st,d=play("GET",f"{PB}/edits/{eid}/{path}"); out[key]={"status":st,"data":d}
        langs=[l.get("language") for l in out["listings"]["data"].get("listings",[])]
        types=["icon","featureGraphic","phoneScreenshots","sevenInchScreenshots","tenInchScreenshots","tvBanner","tvScreenshots","wearScreenshots"]
        imgs={}
        for lang in langs:
            imgs[lang]={}
            for t in types:
                st,d=play("GET",f"{PB}/edits/{eid}/listings/{lang}/{t}")
                lst=d.get("images",[]) if isinstance(d,dict) else []
                recs=[]
                for i,im in enumerate(lst):
                    rec={"id":im.get("id"),"url":im.get("url"),"sha1":im.get("sha1"),"sha256":im.get("sha256")}
                    if im.get("url"):
                        ext="png"
                        rec["download"]=dl(im["url"],f"play_{lang}_{t}_{i}.png")
                    recs.append(rec)
                imgs[lang][t]={"status":st,"count":len(lst),"images":recs}
        out["images"]=imgs
    finally:
        st,d=play("DELETE",f"{PB}/edits/{eid}"); out["edit_delete"]=st
    # products
    st,d=play("GET",PB+"/subscriptions?pageSize=100"); out["subscriptions"]={"status":st,"data":d}
    subs=d.get("subscriptions",[]) if isinstance(d,dict) else []
    offers={}
    for s in subs:
        for bp in s.get("basePlans",[]):
            st2,d2=play("GET",f"{PB}/subscriptions/{s['productId']}/basePlans/{bp['basePlanId']}/offers?pageSize=100")
            offers[s["productId"]+"/"+bp["basePlanId"]]={"status":st2,"data":d2}
    out["subscription_offers"]=offers
    st,d=play("GET",PB+"/onetimeproducts?pageSize=100"); out["onetimeproducts"]={"status":st,"data":d}
    st,d=play("GET",PB+"/inappproducts?maxResults=100"); out["inappproducts_legacy"]={"status":st,"data":d}
    # reviews paginate
    reviews=[]; token=None; pages=[]
    for pg in range(6):
        url=PB+"/reviews?maxResults=100&translationLanguage=en"+(f"&token={token}" if token else "")
        st,d=play("GET",url); pages.append(st)
        if st>=400: out["reviews_error"]=d; break
        reviews+=d.get("reviews",[])
        token=(d.get("tokenPagination") or {}).get("nextPageToken")
        if not token: break
    out["reviews"]={"pages_status":pages,"count":len(reviews),"items":reviews}
    return out
sect("play",play_main)

def play_siblings():
    cands=["com.roidnet.islamic.wallpapers","com.roidnet.islamicwallpapers","com.roidnet.wallpapers.backgrounds.offline",
    "com.roidnet.wallpapers.letters.backgrounds","com.roidnet.luxury.hearts.wallpapers","com.roidnet.rose.flower.wallpapers",
    "com.roidnet.pinkwallpaper","com.roidnet.pink.wallpaper","com.roidnet.phonewallpaper"]
    out={}
    for pkg in cands:
        base=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
        st,edit=play("POST",base+"/edits")
        rec={"edit_insert":st}
        if st<400 and edit.get("id"):
            eid=edit["id"]
            st2,d=play("GET",f"{base}/edits/{eid}/listings")
            rec["listings"]=[{"language":l.get("language"),"title":l.get("title"),"short":l.get("shortDescription")} for l in d.get("listings",[])]
            st3,d3=play("GET",f"{base}/edits/{eid}/tracks")
            rec["tracks"]=[{"track":t.get("track"),"releases":[{"status":r.get("status"),"versionCodes":r.get("versionCodes"),"name":r.get("name")} for r in t.get("releases",[])]} for t in d3.get("tracks",[])]
            play("DELETE",f"{base}/edits/{eid}")
        else:
            rec["error"]=str(edit)[:300]
        out[pkg]=rec
    return out
sect("play_siblings",play_siblings)

# ---------- App Store Connect ----------
import jwt
now=int(time.time())
tok=jwt.encode({"iss":"b2ce6a35-e81a-49bf-8d70-71266b8ae739","iat":now,"exp":now+900,"aud":"appstoreconnect-v1"},
    os.environ["ASC_KEY_P8"].strip(),algorithm="ES256",headers={"kid":"XNCL6YSP92","typ":"JWT"})
AH={"Authorization":"Bearer "+tok}
AB="https://api.appstoreconnect.apple.com"
def asc(path):
    r=requests.get(AB+path,headers=AH,timeout=60)
    try: d=r.json()
    except: d={"raw":r.text[:1000]}
    return r.status_code,d
def asc_all(path,maxpages=5):
    items=[]; inc=[]; url=path; statuses=[]
    for _ in range(maxpages):
        st,d=asc(url); statuses.append(st)
        if st>=400: return {"statuses":statuses,"error":d,"data":items,"included":inc}
        items+=d.get("data",[]) if isinstance(d.get("data"),list) else [d.get("data")]
        inc+=d.get("included",[])
        nxt=(d.get("links") or {}).get("next")
        if not nxt: break
        url=nxt.replace(AB,"")
    return {"statuses":statuses,"data":items,"included":inc}
def asc_main():
    out={}
    st,d=asc("/v1/apps?filter[bundleId]=com.roidnet.phonewallpaper")
    out["app_lookup"]={"status":st,"data":d}
    print("ASC lookup",st,str(d)[:400],flush=True)
    aid="6447482174"; out["app_id"]=aid
    out["app"]=asc(f"/v1/apps/{aid}")
    out["appInfos"]=asc_all(f"/v1/apps/{aid}/appInfos?include=primaryCategory,secondaryCategory,primarySubcategoryOne,primarySubcategoryTwo&limit=10")
    for inf in out["appInfos"]["data"]:
        iid=inf["id"]
        out.setdefault("appInfoLocalizations",{})[iid]=asc_all(f"/v1/appInfos/{iid}/appInfoLocalizations?limit=50")
        out.setdefault("ageRating",{})[iid]=asc(f"/v1/appInfos/{iid}/ageRatingDeclaration")
    out["versions"]=asc_all(f"/v1/apps/{aid}/appStoreVersions?limit=10&include=build")
    for v in out["versions"]["data"][:4]:
        vid=v["id"]; vs=v["attributes"].get("versionString")
        locs=asc_all(f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50")
        out.setdefault("versionLocalizations",{})[vs]=locs
        out.setdefault("reviewDetail",{})[vs]=asc(f"/v1/appStoreVersions/{vid}/appStoreReviewDetail")
        for loc in locs["data"]:
            lid=loc["id"]; locale=loc["attributes"].get("locale")
            ss=asc_all(f"/v1/appStoreVersionLocalizations/{lid}/appScreenshotSets?include=appScreenshots&limit=50")
            out.setdefault("screenshotSets",{})[f"{vs}/{locale}"]=ss
            # download screenshots for live+draft only, first locales
            if vs in ("1.3.5","2.0.13"):
                for inc in ss.get("included",[]):
                    if inc.get("type")=="appScreenshots":
                        a=inc.get("attributes",{}); ia=a.get("imageAsset") or {}
                        if ia.get("templateUrl"):
                            w=min(ia.get("width",600),660); h=int(ia.get("height",1200)*w/max(ia.get("width",660),1))
                            url=ia["templateUrl"].replace("{w}",str(w)).replace("{h}",str(h)).replace("{f}","png")
                            dl(url,f"asc_{vs}_{locale}_{inc['id'][:8]}.png")
            pv=asc_all(f"/v1/appStoreVersionLocalizations/{lid}/appPreviewSets?include=appPreviews&limit=50")
            out.setdefault("previewSets",{})[f"{vs}/{locale}"]=pv
    out["assetLibraryImages"]=asc_all(f"/v1/appAssetLibraries/{aid}/images?limit=200&include=placements")
    out["subscriptionGroups"]=asc_all(f"/v1/apps/{aid}/subscriptionGroups?limit=50")
    for g in out["subscriptionGroups"]["data"]:
        gid=g["id"]
        out.setdefault("groupLocalizations",{})[gid]=asc_all(f"/v1/subscriptionGroups/{gid}/subscriptionGroupLocalizations?limit=50")
        subs=asc_all(f"/v1/subscriptionGroups/{gid}/subscriptions?limit=50")
        out.setdefault("subscriptions",{})[gid]=subs
        for s in subs["data"]:
            sid=s["id"]
            out.setdefault("subLocalizations",{})[sid]=asc_all(f"/v1/subscriptions/{sid}/subscriptionLocalizations?limit=50")
            out.setdefault("subPrices",{})[sid]=asc_all(f"/v1/subscriptions/{sid}/prices?include=subscriptionPricePoint,territory&limit=200")
            out.setdefault("subIntroOffers",{})[sid]=asc_all(f"/v1/subscriptions/{sid}/introductoryOffers?limit=50")
            out.setdefault("subPromotionalOffers",{})[sid]=asc_all(f"/v1/subscriptions/{sid}/promotionalOffers?limit=50")
    out["inAppPurchases"]=asc_all(f"/v1/apps/{aid}/inAppPurchasesV2?limit=200")
    for p in out["inAppPurchases"]["data"]:
        pid=p["id"]
        out.setdefault("iapLocalizations",{})[pid]=asc_all(f"/v2/inAppPurchases/{pid}/inAppPurchaseLocalizations?limit=50")
        out.setdefault("iapPriceSchedule",{})[pid]=asc(f"/v2/inAppPurchases/{pid}/iapPriceSchedule?include=manualPrices,automaticPrices")
    out["appPriceSchedule"]=asc(f"/v1/apps/{aid}/appPriceSchedule?include=manualPrices,automaticPrices,baseTerritory")
    out["availability"]=asc_all(f"/v2/appAvailabilities/{aid}/territoryAvailabilities?limit=200",maxpages=3)
    out["customerReviews"]=asc_all(f"/v1/apps/{aid}/customerReviews?sort=-createdDate&limit=200",maxpages=3)
    out["builds"]=asc_all(f"/v1/builds?filter[app]={aid}&sort=-uploadedDate&limit=15&include=preReleaseVersion")
    out["customProductPages"]=asc_all(f"/v1/apps/{aid}/appCustomProductPages?limit=50")
    out["appEvents"]=asc_all(f"/v1/apps/{aid}/appEvents?limit=50")
    out["reviewSubmissions"]=asc_all(f"/v1/reviewSubmissions?filter[app]={aid}&limit=20")
    return out
sect("asc",asc_main)

# ---------- iTunes public API ----------
def itunes():
    out={"lookup":{},"search":{}}
    for c in ["US","SA","EG","TR","AE","KW","JO","IQ","MA","DZ","DE","GB","FR"]:
        r=requests.get("https://itunes.apple.com/lookup",params={"id":"6447482174","country":c},timeout=60)
        d=r.json() if r.status_code==200 else {}
        res=(d.get("results") or [None])[0]
        if res:
            keep={k:res.get(k) for k in ["trackName","version","releaseDate","currentVersionReleaseDate","averageUserRating","userRatingCount","averageUserRatingForCurrentVersion","userRatingCountForCurrentVersion","fileSizeBytes","primaryGenreName","genres","contentAdvisoryRating","languageCodesISO2A","price","currency","minimumOsVersion","sellerName","artistName","artworkUrl512","description","releaseNotes","trackViewUrl","supportedDevices"]}
            keep["screenshotCount"]=len(res.get("screenshotUrls",[])); keep["ipadScreenshotCount"]=len(res.get("ipadScreenshotUrls",[]))
            keep["screenshotUrls"]=res.get("screenshotUrls",[]); keep["ipadScreenshotUrls"]=res.get("ipadScreenshotUrls",[])
            out["lookup"][c]=keep
            if c in ("US","SA"):
                if res.get("artworkUrl512"): dl(res["artworkUrl512"],f"itunes_icon_{c}.png")
                for i,u in enumerate(res.get("screenshotUrls",[])): dl(u,f"itunes_{c}_shot_{i}.png")
        else:
            out["lookup"][c]={"status":r.status_code,"resultCount":d.get("resultCount")}
    terms=["cute wallpapers","luxury wallpapers","wallpapers offline","girly wallpapers","aesthetic wallpapers","خلفيات فخمة","خلفيات جوال","خلفيات بنات"]
    for c in ["US","SA"]:
        for term in terms:
            r=requests.get("https://itunes.apple.com/search",params={"term":term,"country":c,"entity":"software","limit":50},timeout=60)
            d=r.json() if r.status_code==200 else {"results":[]}
            res=d.get("results",[])
            rank=[i+1 for i,x in enumerate(res) if str(x.get("trackId"))=="6447482174"]
            top=[{"rank":i+1,"id":x.get("trackId"),"name":x.get("trackName"),"seller":x.get("sellerName"),"rating":x.get("averageUserRating"),"ratings":x.get("userRatingCount"),"sizeMB":round(int(x.get("fileSizeBytes",0))/1048576,1) if x.get("fileSizeBytes") else None,"version":x.get("version"),"updated":x.get("currentVersionReleaseDate"),"price":x.get("price"),"genre":x.get("primaryGenreName"),"langs":len(x.get("languageCodesISO2A",[]))} for i,x in enumerate(res[:15])]
            out["search"][f"{c}:{term}"]={"resultCount":d.get("resultCount"),"ourRank":rank[0] if rank else None,"top":top}
    # sibling / seller search
    for term in ["RoidNet wallpapers","pink wallpapers cute","islamic wallpapers"]:
        r=requests.get("https://itunes.apple.com/search",params={"term":term,"country":"US","entity":"software","limit":50},timeout=60)
        d=r.json() if r.status_code==200 else {"results":[]}
        out["search"][f"US:{term}"]={"resultCount":d.get("resultCount"),"roidnet":[{"rank":i+1,"id":x.get("trackId"),"name":x.get("trackName"),"bundleId":x.get("bundleId"),"rating":x.get("averageUserRating"),"ratings":x.get("userRatingCount")} for i,x in enumerate(d.get("results",[])) if "roidnet" in (x.get("sellerName","")+x.get("bundleId","")).lower()]}
    return out
sect("itunes",itunes)
save(); print("DONE errors",len(R["errors"]))
