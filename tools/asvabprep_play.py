#!/usr/bin/env python3
"""asvabprep Play: audit/apply images (phone+feature+7in+10in x3 locales),
production release from highest bundle, notes, send, read-back."""
import os,json,glob
MODE=os.environ.get("MODE","audit"); PKG="com.roidnet.asvabprep"
LOCALES=["en-US","ar","es-419"]
NOTES={
 "en-US":"🎉 Our First Release\n\n✅ 1104 original ASVAB questions\n⚡ 9 sections with explained answers\n✨ Timed field test, like the real exam\n🛠️ Works offline, no account needed\n⭐ Enjoying the app? Your rating helps us grow!",
 "ar":"🎉 إصدارنا الأول\n\n✅ 1104 سؤالًا أصليًا لاختبار ASVAB\n⚡ 9 أقسام مع شرح كل إجابة\n✨ اختبار ميداني بوقت كما في الاختبار الحقيقي\n🛠️ يعمل بدون إنترنت وبدون حساب\n⭐ إذا أعجبك التطبيق، تقييمك يدعمنا!",
 "es-419":"🎉 Nuestro primer lanzamiento\n\n✅ 1104 preguntas originales del ASVAB\n⚡ 9 secciones con respuestas explicadas\n✨ Prueba de campo cronometrada\n🛠️ Funciona sin conexión, sin cuenta\n⭐ ¿Te gusta la app? ¡Tu valoración nos ayuda!"}
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
info=json.loads(os.environ["PLAY_SA_JSON"])
c=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
s=AuthorizedSession(c)
B=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
U=f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}"
def counts(eid):
 out={}
 for loc in LOCALES:
  out[loc]={}
  for t in ["icon","featureGraphic","phoneScreenshots","sevenInchScreenshots","tenInchScreenshots"]:
   r=s.get(f"{B}/edits/{eid}/listings/{loc}/{t}"); out[loc][t]=len(r.json().get("images",[])) if r.ok else f"err{r.status_code}"
 print("IMAGE_COUNTS",json.dumps(out),flush=True); return out
def state(eid,tag):
 r=s.get(f"{B}/edits/{eid}/tracks"); print(tag,"TRACKS",r.status_code,json.dumps(r.json(),ensure_ascii=False)[:2000],flush=True)
 r=s.get(f"{B}/edits/{eid}/bundles"); print(tag,"BUNDLES",[b.get("versionCode") for b in r.json().get("bundles",[])],flush=True)
 r=s.get(f"{B}/edits/{eid}/listings")
 for l in r.json().get("listings",[]): print(tag,"LISTING",l.get("language"),repr(l.get("title")),len(l.get("shortDescription") or ""),len(l.get("fullDescription") or ""),flush=True)
 counts(eid)
e=s.post(B+"/edits",json={}); e.raise_for_status(); eid=e.json()["id"]; print("EDIT",eid,MODE,flush=True)
state(eid,"BEFORE")
if MODE=="audit":
 s.delete(f"{B}/edits/{eid}"); print("RESULT audit-ok"); raise SystemExit
# listings + contact + icon
for loc in LOCALES:
 base=f"art/fastlane/metadata/android/{loc}"
 body={"language":loc,"title":open(f"{base}/title.txt").read().strip(),
  "shortDescription":open(f"{base}/short_description.txt").read().strip(),
  "fullDescription":open(f"{base}/full_description.txt").read().strip()}
 r=s.put(f"{B}/edits/{eid}/listings/{loc}",json=body); print("LISTING_PUT",loc,r.status_code,r.text[:300],flush=True); assert r.ok
r=s.patch(f"{B}/edits/{eid}/details",json={"contactEmail":"info@roidnet.com","contactWebsite":"https://roidnet.com","contactPhone":"+905510185488","defaultLanguage":"en-US"})
print("DETAILS_PATCH",r.status_code,r.text[:300],flush=True)
from PIL import Image
import io
im=Image.open("art/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png").convert("RGB").resize((512,512))
buf=io.BytesIO(); im.save(buf,format="PNG"); icon=buf.getvalue()
for loc in LOCALES:
 s.delete(f"{B}/edits/{eid}/listings/{loc}/icon")
 r=s.post(f"{U}/edits/{eid}/listings/{loc}/icon?uploadType=media",data=icon,headers={"Content-Type":"image/png"})
 print("ICON",loc,r.status_code,r.text[:200],flush=True)
# apply images
for loc in LOCALES:
 base=f"art/fastlane/metadata/android/{loc}/images"
 jobs=[("featureGraphic",[f"{base}/featureGraphic.png"]),
       ("phoneScreenshots",sorted(glob.glob(f"{base}/phoneScreenshots/*.png"))),
       ("sevenInchScreenshots",sorted(glob.glob(f"{base}/sevenInchScreenshots/*.png"))),
       ("tenInchScreenshots",sorted(glob.glob(f"{base}/tenInchScreenshots/*.png")))]
 for t,files in jobs:
  assert files,(loc,t)
  r=s.delete(f"{B}/edits/{eid}/listings/{loc}/{t}"); print("DELETE",loc,t,r.status_code,flush=True)
  n=0
  for f in files:
   r=s.post(f"{U}/edits/{eid}/listings/{loc}/{t}?uploadType=media",data=open(f,"rb").read(),headers={"Content-Type":"image/png"})
   if r.ok: n+=1
   else: print("REJECTED",loc,t,f,r.status_code,r.text[:300],flush=True)
  print("UPLOADED",loc,t,n,"/",len(files),flush=True); assert n==len(files)
cnt=counts(eid)
assert all(cnt[l]["phoneScreenshots"]>=8 and cnt[l]["featureGraphic"]>=1 and cnt[l]["sevenInchScreenshots"]>=8 and cnt[l]["tenInchScreenshots"]>=8 for l in LOCALES),cnt
# production release highest bundle
r=s.get(f"{B}/edits/{eid}/bundles"); codes=[b["versionCode"] for b in r.json().get("bundles",[])]; code=max(codes)
print("PRODUCTION_CODE",code,flush=True)
body={"track":"production","releases":[{"name":f"1.3.0 ({code})","versionCodes":[str(code)],"status":"completed",
 "releaseNotes":[{"language":k,"text":v} for k,v in NOTES.items()]}]}
r=s.put(f"{B}/edits/{eid}/tracks/production",json=body); print("TRACK_PUT",r.status_code,r.text[:500],flush=True); assert r.ok
r=s.post(f"{B}/edits/{eid}:validate"); print("VALIDATE",r.status_code,r.text[:500],flush=True)
r=s.post(f"{B}/edits/{eid}:commit",params={"changesNotSentForReview":"false"})
print("COMMIT",r.status_code,r.text[:800],flush=True); assert r.ok
# read-back
e=s.post(B+"/edits",json={}); eid2=e.json()["id"]; state(eid2,"AFTER"); s.delete(f"{B}/edits/{eid2}")
print("RESULT apply-ok")
