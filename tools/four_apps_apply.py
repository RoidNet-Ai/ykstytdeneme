import os, json, time, re, hashlib, pathlib, sys
import requests, jwt
from google.oauth2 import service_account
import google.auth.transport.requests as gtr
SLUG=os.environ["SLUG"]; PKG=f"com.roidnet.{SLUG}"; SRC=pathlib.Path(os.environ.get("APP_SRC","app-src"))
def log(*a): print(*a,flush=True)
CFG={
 "giftplanner":{"cat":"LIFESTYLE","cat2":"SHOPPING","title_en":"Gift Budget Planner","title_ar":"مخطط ميزانية الهدايا",
  "short_en":"Who, what, when, and what the whole year of gifts costs.","short_ar":"لمن وماذا ومتى وكم تكلف هدايا العام كله.",
  "sub_en":"Who, what, when, and cost","sub_ar":"لمن وماذا وكم",
  "kw_en":"gifts,budget,occasions,birthdays,christmas,wedding,present ideas,spending,offline",
  "kw_ar":"هدايا,ميزانية,مناسبات,أعياد ميلاد,زواج,أفكار هدايا,مصروف,دون,إنترنت",
  "prods":[("pro_lifetime",6.99,"otp","Pro Lifetime","Remove all ads and lift the free record limit, forever."),("pro_lifetime_discount",4.99,"otp","Pro Lifetime Offer","The same lifetime unlock at a lower price.")]},
 "coparenting":{"cat":"LIFESTYLE","cat2":"PRODUCTIVITY","title_en":"Co-Parent Calendar & Costs","title_ar":"تقويم الحضانة والمصاريف",
  "short_en":"The schedule, the swaps and what each parent owes, in one record.","short_ar":"الجدول وعمليات التسليم وما على كل طرف، في سجل واحد.",
  "sub_en":"Schedule and what each owes","sub_ar":"الجدول وما على كل طرف",
  "kw_en":"co-parenting,custody,calendar,handover,shared expenses,child support,divorce,offline",
  "kw_ar":"حضانة,تقويم,تسليم,مصاريف مشتركة,نفقة,طلاق,سجل,دون,إنترنت",
  "prods":[("pro_lifetime",9.99,"otp","Pro Lifetime","Remove all ads and lift the free record limit, forever."),("pro_lifetime_discount",6.99,"otp","Pro Lifetime Offer","The same lifetime unlock at a lower price.")]},
 "citation":{"cat":"PRODUCTIVITY","cat2":"EDUCATION","title_en":"Citation Builder: Five Styles","title_ar":"منشئ المراجع: ثمانية أنماط",
  "short_en":"A reference, an in-text citation and a list, in eight styles.","short_ar":"مرجع واستشهاد في المتن وقائمة، بثمانية أنماط.",
  "sub_en":"Eight styles, one source","sub_ar":"ثمانية أنماط ومصدر واحد",
  "kw_en":"references,bibliography,apa,mla,harvard,chicago,ieee,ama,vancouver,turabian,citation,essay,offline",
  "kw_ar":"مراجع,مصادر,بحث,مقال,دون,إنترنت,عربي",
  "prods":[("pro_weekly",1.99,"P1W","Pro Weekly","Remove all ads and lift the free source limit."),("pro_monthly",4.99,"P1M","Pro Monthly","Remove all ads and lift the free source limit."),("pro_yearly",24.99,"P1Y","Pro Yearly","Remove all ads and lift the free source limit."),("pro_lifetime",39.99,"otp","Pro Lifetime","Remove all ads and lift the free source limit, forever."),("pro_yearly_discount",14.99,"P1Y","Pro Yearly Offer","The same yearly unlock at a lower price."),("pro_lifetime_discount",24.99,"otp","Pro Lifetime Offer","The same lifetime unlock at a lower price.")]},
 "kneerehab":{"cat":"MEDICAL","cat2":"HEALTH_AND_FITNESS","title_en":"Knee & Hip Rehab Plan","title_ar":"خطة تأهيل الركبة والورك",
  "short_en":"Twelve weeks of exercises, walking targets and signs after joint surgery.","short_ar":"اثنا عشر أسبوعاً من التمارين وأهداف المشي والعلامات التحذيرية بعد تبديل المفصل.",
  "sub_en":"Twelve weeks, step by step","sub_ar":"اثنا عشر أسبوعاً خطوة بخطوة",
  "kw_en":"knee rehab,hip replacement,physiotherapy,knee pain,rehab tracker,surgery recovery,exercises",
  "kw_ar":"تأهيل الركبة,تبديل الركبة,تمارين الركبة,تبديل الورك,تمارين بعد العملية",
  "prods":[("pro_weekly",2.99,"P1W","Pro Weekly","Remove all ads and open the appointment sheet."),("pro_monthly",5.99,"P1M","Pro Monthly","Remove all ads and open the appointment sheet."),("pro_yearly",29.99,"P1Y","Pro Yearly","Remove all ads and open the appointment sheet."),("pro_lifetime",49.99,"otp","Pro Lifetime","Remove all ads and open the appointment sheet, forever."),("pro_yearly_discount",19.99,"P1Y","Pro Yearly Offer","The same yearly unlock at a lower price."),("pro_lifetime_discount",34.99,"otp","Pro Lifetime Offer","The same lifetime unlock at a lower price.")]},
}[SLUG]
FOOT_EN="\n\nFor support and inquiries: info@roidnet.com\nTerms of Use (EULA): https://roidnet.com/links/app-terms.html\nPrivacy Policy: https://roidnet.com/links/app-privacy.html"
FOOT_AR="\n\nللدعم والاستفسار: info@roidnet.com\nشروط الاستخدام: https://roidnet.com/links/app-terms.html\nسياسة الخصوصية: https://roidnet.com/links/app-privacy.html"
def full_descs():
 txt=(SRC/"docs/store-copy.md").read_text()
 if SLUG=="kneerehab":
  parts=re.split(r"Full description:\n\n",txt)
  en=parts[1].split("\n## Arabic")[0].strip(); ar=parts[2].split("\n## Screenshot")[0].strip()
 else:
  en=txt.split("English:\n\n",1)[1].split("\nArabic:\n\n",1)[0].strip()
  ar=txt.split("\nArabic:\n\n",1)[1].split("\n## App Store",1)[0].strip()
 return en+FOOT_EN, ar+FOOT_AR
FULL_EN,FULL_AR=full_descs(); log("DESC len",len(FULL_EN),len(FULL_AR))
# ---------- Play ----------
sa=json.loads(os.environ["PLAY_SA_JSON"])
creds=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(gtr.Request()); PH={"Authorization":"Bearer "+creds.token}
PB=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
def play(m,path,body=None,raw=None,ctype=None,base=PB):
 h=dict(PH)
 if ctype: h["Content-Type"]=ctype
 r=requests.request(m,base+path,headers=h,json=body,data=raw,timeout=300)
 try: d=r.json()
 except: d={"raw":r.text[:500]}
 log("PLAY",m,path.split("?")[0],r.status_code,json.dumps(d)[:350] if r.status_code>=400 else "")
 return r.status_code,d
def money(v,cur="USD"):
 u=int(v); return {"currencyCode":cur,"units":str(u),"nanos":int(round((v-u)*1e9))}
def convert(usd):
 s,d=play("POST","/pricing:convertRegionPrices",{"price":money(usd)})
 return (d.get("convertedRegionPrices",{}),d.get("convertedOtherRegionsPrice",{})) if s<400 else ({},{})
def play_apply():
 s,d=play("POST","/edits",{}); eid=d["id"]
 play("PUT",f"/edits/{eid}/details",{"defaultLanguage":"en-US","contactEmail":"info@roidnet.com","contactWebsite":"https://roidnet.com","contactPhone":"+905510185488"})
 for loc,title,short,full in [("en-US",CFG["title_en"],CFG["short_en"],FULL_EN),("ar",CFG["title_ar"],CFG["short_ar"],FULL_AR)]:
  play("PUT",f"/edits/{eid}/listings/{loc}",{"language":loc,"title":title[:30],"shortDescription":short[:80],"fullDescription":full[:4000]})
  lang="en" if loc=="en-US" else "ar"
  # icon 512 from iOS 1024
  try:
   from PIL import Image; import io
   icon=SRC/"ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png"
   im=Image.open(icon).convert("RGB").resize((512,512)); buf=io.BytesIO(); im.save(buf,"PNG")
   play("POST",f"/edits/{eid}/listings/{loc}/icon?uploadType=media",raw=buf.getvalue(),ctype="image/png",base=f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}")
  except Exception as e: log("ICON_ERR",e)
  for kind,pat in [("featureGraphic",f"store/screenshots/graphics/{lang}/*.png"),("phoneScreenshots",f"store/screenshots/google-play/{lang}/*.png"),("tenInchScreenshots",f"store/screenshots/google-play-tablet/{lang}/*.png")]:
   files=sorted(SRC.glob(pat)); log("PLAY_IMG_FILES",loc,kind,len(files))
   if kind!="featureGraphic" and files:
    play("DELETE",f"/edits/{eid}/listings/{loc}/{kind}")
   for f in files[:8]:
    play("POST",f"/edits/{eid}/listings/{loc}/{kind}?uploadType=media",raw=f.read_bytes(),ctype="image/png",base=f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}")
 s,d=play("POST",f"/edits/{eid}:commit?changesNotSentForReview=true",{})
 if s>=400:
  s,d=play("POST",f"/edits/{eid}:commit",{})
 log("PLAY_LISTINGS_COMMIT",s)
 # products
 for pid,price,kind,name,desc in CFG["prods"]:
  conv,other=convert(price)
  if kind=="otp":
   regional=[{"regionCode":rc,"price":(p.get("price") if isinstance(p,dict) and "price" in p else p),"availability":"AVAILABLE"} for rc,p in conv.items()]
   if not any(x["regionCode"]=="US" for x in regional): regional.append({"regionCode":"US","price":money(price),"availability":"AVAILABLE"})
   body={"packageName":PKG,"productId":pid,"listings":[{"languageCode":"en-US","title":name,"description":desc}],
    "purchaseOptions":[{"purchaseOptionId":"buy","buyOption":{"legacyCompatible":True},"regionalPricingAndAvailabilityConfigs":regional,
     "newRegionsConfig":{"usdPrice":(other or {}).get("usdPrice",money(price)),"eurPrice":(other or {}).get("eurPrice",money(round(price*0.92,2),"EUR")),"availability":"AVAILABLE"}}]}
   s,d=play("POST","/oneTimeProducts:batchUpdate",{"requests":[{"oneTimeProduct":body,"updateMask":"listings,purchaseOptions","regionsVersion":{"version":"2026/01"},"allowMissing":True,"latencyTolerance":"PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
   if s<400: play("POST",f"/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates",{"requests":[{"activatePurchaseOptionRequest":{"packageName":PKG,"productId":pid,"purchaseOptionId":"buy"}}]})
  else:
   base_id={"P1W":"weekly","P1M":"monthly","P1Y":"yearly"}[kind] + ("-discount" if "discount" in pid else "")
   regional=[{"regionCode":rc,"newSubscriberAvailability":True,"price":(p.get("price") if isinstance(p,dict) and "price" in p else p)} for rc,p in conv.items()]
   if not any(x["regionCode"]=="US" for x in regional): regional.append({"regionCode":"US","newSubscriberAvailability":True,"price":money(price)})
   body={"packageName":PKG,"productId":pid,"listings":[{"languageCode":"en-US","title":name,"description":desc,"benefits":[]}],
    "basePlans":[{"basePlanId":base_id,"autoRenewingBasePlanType":{"billingPeriodDuration":kind,"gracePeriodDuration":"P3D","accountHoldDuration":"P30D","resubscribeState":"RESUBSCRIBE_STATE_ACTIVE","prorationMode":"SUBSCRIPTION_PRORATION_MODE_CHARGE_ON_NEXT_BILLING_DATE"},
     "regionalConfigs":regional,"otherRegionsConfig":{"usdPrice":(other or {}).get("usdPrice",money(price)),"eurPrice":(other or {}).get("eurPrice",money(round(price*0.92,2),"EUR")),"newSubscriberAvailability":True}}]}
   s,d=play("POST",f"/subscriptions?productId={pid}&regionsVersion.version=2026/01",body)
   if s>=400:
    s,d=play("PATCH",f"/subscriptions/{pid}?updateMask=listings,basePlans&regionsVersion.version=2026/01&allowMissing=true",body)
   if s<400: play("POST",f"/subscriptions/{pid}/basePlans:batchUpdateStates",{"requests":[{"activateBasePlanRequest":{"packageName":PKG,"productId":pid,"basePlanId":base_id}}]})
 s,d=play("GET","/subscriptions?pageSize=50"); log("PLAY_SUBS_READBACK",s,json.dumps(d)[:2500])
 s,d=play("GET","/oneTimeProducts?pageSize=50"); log("PLAY_OTP_READBACK",s,json.dumps(d)[:2500])
 # Data Safety
 try:
  import csv,io
  raw=requests.get(f"https://raw.githubusercontent.com/RoidNet-Ai/roidnet-dashboard/main/apps/data-safety/{SLUG}.csv",timeout=60).text
  rows=list(csv.DictReader(io.StringIO(raw)))
  types=sorted({r["Question ID (machine readable)"].split(":")[1] for r in rows if r["Question ID (machine readable)"].startswith("PSL_DATA_USAGE_RESPONSES:") and r["Response value"].strip().lower()=="true"})
  blank=[r["Question ID (machine readable)"] for r in rows if "PSL_DATA_USAGE_EPHEMERAL" in r["Question ID (machine readable)"] and any(t in r["Question ID (machine readable)"] for t in types) and not r["Response value"].strip()]
  log("DATASAFETY types",types,"blank_ephemeral",len(blank))
  s,d=play("POST","/dataSafety",{"safetyLabels":raw}); log("DATASAFETY_POST",s)
 except Exception as e: log("DATASAFETY_ERR",e)
# ---------- ASC ----------
now=int(time.time())
tok=jwt.encode({"iss":os.environ.get("ASC_ISSUER_ID","b2ce6a35-e81a-49bf-8d70-71266b8ae739"),"iat":now,"exp":now+1200,"aud":"appstoreconnect-v1"},os.environ["ASC_KEY_P8"],algorithm="ES256",headers={"kid":os.environ.get("ASC_KEY_ID","XNCL6YSP92"),"typ":"JWT"})
AH={"Authorization":"Bearer "+tok}; AB="https://api.appstoreconnect.apple.com"
def asc(m,path,body=None):
 r=requests.request(m,AB+path,headers=AH,json=body,timeout=300)
 try: d=r.json()
 except: d={"raw":r.text[:500]}
 log("ASC",m,path.split("?")[0],r.status_code,json.dumps(d)[:400] if r.status_code>=400 else "")
 return r.status_code,d
def asc_all(path):
 out=[]; url=path
 while url:
  s,d=asc("GET",url if url.startswith("/") else url.replace(AB,""))
  if s!=200: return out
  out+=d.get("data",[]); url=(d.get("links") or {}).get("next")
 return out
def upload_asset(create_path,ctype,rel_key,rel_type,rel_id,raw,fname):
 s,d=asc("POST",create_path,{"data":{"type":ctype,"attributes":{"fileName":fname,"fileSize":len(raw)},"relationships":{rel_key:{"data":{"type":rel_type,"id":rel_id}}}}})
 if s>=400: return None
 aid=d["data"]["id"]
 for op in d["data"]["attributes"].get("uploadOperations") or []:
  headers={h["name"]:h["value"] for h in op.get("requestHeaders",[])}
  r=requests.request(op["method"],op["url"],headers=headers,data=raw[op["offset"]:op["offset"]+op["length"]],timeout=300)
  log("ASC_UPLOAD_PART",fname,r.status_code)
 asc("PATCH",f"{create_path}/{aid}",{"data":{"type":ctype,"id":aid,"attributes":{"uploaded":True,"sourceFileChecksum":hashlib.md5(raw).hexdigest()}}})
 return aid
def asc_apply():
 apps=asc_all(f"/v1/apps?filter[bundleId]={PKG}&limit=5"); aid=apps[0]["id"]; log("ASC_APP_ID",aid)
 asc("PATCH",f"/v1/apps/{aid}",{"data":{"type":"apps","id":aid,"attributes":{"contentRightsDeclaration":"DOES_NOT_USE_THIRD_PARTY_CONTENT"}}})
 vers=asc_all(f"/v1/apps/{aid}/appStoreVersions?limit=10"); ver=vers[0]; vid=ver["id"]
 asc("PATCH",f"/v1/appStoreVersions/{vid}",{"data":{"type":"appStoreVersions","id":vid,"attributes":{"versionString":"1.1.0","copyright":"2026 RoidNet","releaseType":"AFTER_APPROVAL","usesIdfa":True}}})
 notes=(SRC/"docs/app-review-notes.txt").read_text()[:4000]
 locs_data=[("en-US","en",CFG["short_en"],FULL_EN,CFG["kw_en"],CFG["sub_en"],CFG["title_en"]),("ar-SA","ar",CFG["short_ar"],FULL_AR,CFG["kw_ar"],CFG["sub_ar"],CFG["title_ar"])]
 existing={l["attributes"]["locale"]:l for l in asc_all(f"/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50")}
 loc_ids={}
 for loc,lang,short,full,kw,sub,title in locs_data:
  attrs={"description":full[:4000],"keywords":kw[:100],"promotionalText":short[:170],"supportUrl":"https://roidnet.com","marketingUrl":"https://roidnet.com"}
  if loc in existing:
   lid=existing[loc]["id"]; asc("PATCH",f"/v1/appStoreVersionLocalizations/{lid}",{"data":{"type":"appStoreVersionLocalizations","id":lid,"attributes":attrs}})
  else:
   s,d=asc("POST","/v1/appStoreVersionLocalizations",{"data":{"type":"appStoreVersionLocalizations","attributes":{"locale":loc,**attrs},"relationships":{"appStoreVersion":{"data":{"type":"appStoreVersions","id":vid}}}}})
   lid=d["data"]["id"] if s<400 else None
  loc_ids[loc]=lid
  # screenshots
  if lid:
   sets={x["attributes"]["screenshotDisplayType"]:x for x in asc_all(f"/v1/appStoreVersionLocalizations/{lid}/appScreenshotSets?limit=20")}
   for pat,dtype in [(f"store/screenshots/app-store/{lang}/*.png","APP_IPHONE_67"),(f"store/screenshots/ipad/{lang}/*.png","APP_IPAD_PRO_3GEN_129")]:
    files=sorted(SRC.glob(pat)); log("ASC_SHOT_FILES",loc,dtype,len(files))
    if not files: continue
    if dtype in sets: set_id=sets[dtype]["id"]
    else:
     s,d=asc("POST","/v1/appScreenshotSets",{"data":{"type":"appScreenshotSets","attributes":{"screenshotDisplayType":dtype},"relationships":{"appStoreVersionLocalization":{"data":{"type":"appStoreVersionLocalizations","id":lid}}}}})
     if s>=400: continue
     set_id=d["data"]["id"]
    cur=asc_all(f"/v1/appScreenshotSets/{set_id}/appScreenshots?limit=20")
    for c in cur: asc("DELETE",f"/v1/appScreenshots/{c['id']}")
    for f in files[:10]:
     upload_asset("/v1/appScreenshots","appScreenshots","appScreenshotSet","appScreenshotSets",set_id,f.read_bytes(),f.name)
    cur=asc_all(f"/v1/appScreenshotSets/{set_id}/appScreenshots?limit=20")
    log("ASC_SHOTS_READBACK",loc,dtype,len(cur),[c["attributes"].get("assetDeliveryState",{}).get("state") for c in cur])
 infos=asc_all(f"/v1/apps/{aid}/appInfos?limit=10"); iid=infos[0]["id"]
 asc("PATCH",f"/v1/appInfos/{iid}",{"data":{"type":"appInfos","id":iid,"relationships":{"primaryCategory":{"data":{"type":"appCategories","id":CFG["cat"]}},"secondaryCategory":{"data":{"type":"appCategories","id":CFG["cat2"]}}}}})
 ex={l["attributes"]["locale"]:l for l in asc_all(f"/v1/appInfos/{iid}/appInfoLocalizations?limit=50")}
 for loc,lang,short,full,kw,sub,title in locs_data:
  attrs={"subtitle":sub[:30],"privacyPolicyUrl":"https://roidnet.com/links/app-privacy.html"}
  if loc!="en-US": attrs["name"]=title[:30]
  if loc in ex: asc("PATCH",f"/v1/appInfoLocalizations/{ex[loc]['id']}",{"data":{"type":"appInfoLocalizations","id":ex[loc]['id'],"attributes":attrs}})
  else: asc("POST","/v1/appInfoLocalizations",{"data":{"type":"appInfoLocalizations","attributes":{"locale":loc,**attrs},"relationships":{"appInfo":{"data":{"type":"appInfos","id":iid}}}}})
 s,d=asc("GET",f"/v1/appInfos/{iid}/ageRatingDeclaration"); decl=(d.get("data") or {})
 if decl.get("id"):
  attrs={k:"NONE" for k in ("alcoholTobaccoOrDrugUseOrReferences","contests","gamblingSimulated","horrorOrFearThemes","matureOrSuggestiveThemes","medicalOrTreatmentInformation","profanityOrCrudeHumor","sexualContentGraphicAndNudity","sexualContentOrNudity","violenceCartoonOrFantasy","violenceRealistic","violenceRealisticProlongedGraphicOrSadistic")}
  if SLUG=="kneerehab": attrs["medicalOrTreatmentInformation"]="INFREQUENT"
  attrs.update({"gunsOrOtherWeapons":"NONE","socialMedia":False,"gambling":False,"lootBox":False,"unrestrictedWebAccess":False,"advertising":True,"ageAssurance":False,"healthOrWellnessTopics":SLUG=="kneerehab","messagingAndChat":False,"parentalControls":False,"userGeneratedContent":False,"developerAgeRatingInfoUrl":None,"kidsAgeBand":None})
  asc("PATCH",f"/v1/ageRatingDeclarations/{decl['id']}",{"data":{"type":"ageRatingDeclarations","id":decl["id"],"attributes":attrs}})
 s,d=asc("GET",f"/v1/appStoreVersions/{vid}/appStoreReviewDetail"); rd=(d.get("data") or {})
 contact={"contactFirstName":"Muhammad","contactLastName":"RoidNet","contactEmail":"info@roidnet.com","contactPhone":"+905510185488","demoAccountRequired":False,"notes":notes}
 if rd.get("id"): asc("PATCH",f"/v1/appStoreReviewDetails/{rd['id']}",{"data":{"type":"appStoreReviewDetails","id":rd["id"],"attributes":contact}})
 else: asc("POST","/v1/appStoreReviewDetails",{"data":{"type":"appStoreReviewDetails","attributes":contact,"relationships":{"appStoreVersion":{"data":{"type":"appStoreVersions","id":vid}}}}})
 terr=[t["id"] for t in asc_all("/v1/territories?limit=200")]; log("ASC_TERR",len(terr))
 s,d=asc("GET",f"/v2/appAvailabilities/{aid}")
 if s!=200:
  asc("POST","/v2/appAvailabilities",{"data":{"type":"appAvailabilities","attributes":{"availableInNewTerritories":True},"relationships":{"app":{"data":{"type":"apps","id":aid}},"territoryAvailabilities":{"data":[{"type":"territoryAvailabilities","id":"${t%d}"%i} for i in range(len(terr))]}}},"included":[{"type":"territoryAvailabilities","id":"${t%d}"%i,"attributes":{"available":True},"relationships":{"territory":{"data":{"type":"territories","id":t}}}} for i,t in enumerate(terr)]})
 shot_files=sorted(SRC.glob("store/screenshots/app-store/en/*.png"))
 shot_raw=shot_files[0].read_bytes() if shot_files else None
 # IAPs + subs
 existing_iaps={x["attributes"].get("productId"):x for x in asc_all(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50")}
 groups=asc_all(f"/v1/apps/{aid}/subscriptionGroups?limit=10")
 gid=None; existing_subs={}
 if groups:
  gid=groups[0]["id"]
  existing_subs={x["attributes"].get("productId"):x for x in asc_all(f"/v1/subscriptionGroups/{gid}/subscriptions?limit=50")}
 for pid,price,kind,name,desc in CFG["prods"]:
  full_pid=f"{PKG}.{pid}"
  if kind=="otp":
   if full_pid in existing_iaps: iid2=existing_iaps[full_pid]["id"]; log("ASC_IAP_EXISTS",full_pid)
   else:
    s,d=asc("POST","/v2/inAppPurchases",{"data":{"type":"inAppPurchases","attributes":{"name":name,"productId":full_pid,"inAppPurchaseType":"NON_CONSUMABLE","reviewNote":notes[:1000]},"relationships":{"app":{"data":{"type":"apps","id":aid}}}}})
    if s>=400: continue
    iid2=d["data"]["id"]
   locs={l["attributes"].get("locale") for l in asc_all(f"/v2/inAppPurchases/{iid2}/inAppPurchaseLocalizations?limit=50")}
   if "en-US" not in locs:
    vers2=asc_all(f"/v2/inAppPurchases/{iid2}/versions?limit=10")
    if not vers2:
     s,d=asc("POST","/v1/inAppPurchaseVersions",{"data":{"type":"inAppPurchaseVersions","relationships":{"inAppPurchase":{"data":{"type":"inAppPurchases","id":iid2}}}}})
     vers2=[d["data"]] if s<400 and d.get("data") else []
    if vers2: asc("POST","/v2/inAppPurchaseLocalizations",{"data":{"type":"inAppPurchaseLocalizations","attributes":{"locale":"en-US","name":name,"description":desc},"relationships":{"version":{"data":{"type":"inAppPurchaseVersions","id":vers2[0]["id"]}}}}})
   s,d=asc("GET",f"/v2/inAppPurchases/{iid2}/inAppPurchaseAvailability")
   if not d.get("data"):
    asc("POST","/v1/inAppPurchaseAvailabilities",{"data":{"type":"inAppPurchaseAvailabilities","attributes":{"availableInNewTerritories":True},"relationships":{"inAppPurchase":{"data":{"type":"inAppPurchases","id":iid2}},"availableTerritories":{"data":[{"type":"territories","id":t} for t in terr]}}}})
   pp=None
   for p in asc_all(f"/v2/inAppPurchases/{iid2}/pricePoints?filter[territory]=USA&limit=200"):
    if p["attributes"].get("customerPrice")==f"{price:.2f}": pp=p["id"]; break
   log("ASC_IAP_PP",full_pid,price,pp)
   if pp: asc("POST","/v1/inAppPurchasePriceSchedules",{"data":{"type":"inAppPurchasePriceSchedules","relationships":{"inAppPurchase":{"data":{"type":"inAppPurchases","id":iid2}},"baseTerritory":{"data":{"type":"territories","id":"USA"}},"manualPrices":{"data":[{"type":"inAppPurchasePrices","id":"${price1}"}]}}},"included":[{"type":"inAppPurchasePrices","id":"${price1}","attributes":{"startDate":None},"relationships":{"inAppPurchasePricePoint":{"data":{"type":"inAppPurchasePricePoints","id":pp}},"territory":{"data":{"type":"territories","id":"USA"}}}}]})
   if shot_raw:
    s,d=asc("GET",f"/v2/inAppPurchases/{iid2}/appStoreReviewScreenshot")
    if not d.get("data"): upload_asset("/v1/inAppPurchaseAppStoreReviewScreenshots","inAppPurchaseAppStoreReviewScreenshots","inAppPurchaseV2","inAppPurchases",iid2,shot_raw,"paywall.png")
  else:
   if not gid:
    s,d=asc("POST","/v1/subscriptionGroups",{"data":{"type":"subscriptionGroups","attributes":{"referenceName":"Pro"},"relationships":{"app":{"data":{"type":"apps","id":aid}}}}})
    if s>=400: continue
    gid=d["data"]["id"]
    asc("POST","/v1/subscriptionGroupLocalizations",{"data":{"type":"subscriptionGroupLocalizations","attributes":{"locale":"en-US","name":"Pro"},"relationships":{"subscriptionGroup":{"data":{"type":"subscriptionGroups","id":gid}}}}})
   period={"P1W":"ONE_WEEK","P1M":"ONE_MONTH","P1Y":"ONE_YEAR"}[kind]
   if full_pid in existing_subs: sid=existing_subs[full_pid]["id"]; log("ASC_SUB_EXISTS",full_pid)
   else:
    s,d=asc("POST","/v1/subscriptions",{"data":{"type":"subscriptions","attributes":{"name":name,"productId":full_pid,"subscriptionPeriod":period,"reviewNote":notes[:1000],"groupLevel":1},"relationships":{"group":{"data":{"type":"subscriptionGroups","id":gid}}}}})
    if s>=400: continue
    sid=d["data"]["id"]
   locs={l["attributes"].get("locale") for l in asc_all(f"/v1/subscriptions/{sid}/subscriptionLocalizations?limit=50")}
   if "en-US" not in locs:
    asc("POST","/v1/subscriptionLocalizations",{"data":{"type":"subscriptionLocalizations","attributes":{"locale":"en-US","name":name,"description":desc},"relationships":{"subscription":{"data":{"type":"subscriptions","id":sid}}}}})
   s,d=asc("GET",f"/v1/subscriptions/{sid}/subscriptionAvailability")
   if not d.get("data"):
    asc("POST","/v1/subscriptionAvailabilities",{"data":{"type":"subscriptionAvailabilities","attributes":{"availableInNewTerritories":True},"relationships":{"subscription":{"data":{"type":"subscriptions","id":sid}},"availableTerritories":{"data":[{"type":"territories","id":t} for t in terr]}}}})
   pp=None
   for p in asc_all(f"/v1/subscriptions/{sid}/pricePoints?filter[territory]=USA&limit=200"):
    if p["attributes"].get("customerPrice")==f"{price:.2f}": pp=p["id"]; break
   log("ASC_SUB_PP",full_pid,price,pp)
   if pp:
    asc("POST","/v1/subscriptionPrices",{"data":{"type":"subscriptionPrices","attributes":{"startDate":None,"preserveCurrentPrice":False},"relationships":{"subscription":{"data":{"type":"subscriptions","id":sid}},"subscriptionPricePoint":{"data":{"type":"subscriptionPricePoints","id":pp}},"territory":{"data":{"type":"territories","id":"USA"}}}}})
    have=set()
    for pr in asc_all(f"/v1/subscriptions/{sid}/prices?include=territory&limit=200"):
     tr=(pr.get("relationships",{}).get("territory",{}).get("data") or {}).get("id")
     if tr: have.add(tr)
    eq=asc_all(f"/v1/subscriptionPricePoints/{pp}/equalizations?include=territory&limit=200")
    log("ASC_SUB_EQ",full_pid,"have",len(have),"eq",len(eq))
    for e in eq:
     tr=(e.get("relationships",{}).get("territory",{}).get("data") or {}).get("id")
     if not tr or tr in have: continue
     asc("POST","/v1/subscriptionPrices",{"data":{"type":"subscriptionPrices","attributes":{"startDate":None,"preserveCurrentPrice":False},"relationships":{"subscription":{"data":{"type":"subscriptions","id":sid}},"subscriptionPricePoint":{"data":{"type":"subscriptionPricePoints","id":e["id"]}},"territory":{"data":{"type":"territories","id":tr}}}}})
   if shot_raw:
    s,d=asc("GET",f"/v1/subscriptions/{sid}/appStoreReviewScreenshot")
    if not d.get("data"): upload_asset("/v1/subscriptionAppStoreReviewScreenshots","subscriptionAppStoreReviewScreenshots","subscription","subscriptions",sid,shot_raw,"paywall.png")
 for x in asc_all(f"/v1/apps/{aid}/inAppPurchasesV2?limit=50"): log("ASC_IAP_READBACK",x["attributes"].get("productId"),x["attributes"].get("state"))
 if gid:
  for x in asc_all(f"/v1/subscriptionGroups/{gid}/subscriptions?limit=50"): log("ASC_SUB_READBACK",x["attributes"].get("productId"),x["attributes"].get("state"))
 log("ASC_VERSION_READBACK",[v["attributes"] for v in asc_all(f"/v1/apps/{aid}/appStoreVersions?limit=5")])
play_apply(); asc_apply(); log("FOUR_APPLY_DONE",SLUG)
