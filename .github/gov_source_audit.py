#!/usr/bin/env python3
"""Audit/fix gov-source links + disclaimer in Play descriptions, worked apps only."""
import json,os,re,sys
from pathlib import Path
EXCLUDE={"ttccoatings","wassel.delivery.order","wassel.delivery.order.admin"}
PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
MODE=os.environ.get("MODE","audit")
# official source per slug (exam authority / government)
SOURCES={
 "asvabprep":"https://www.officialasvab.com",
 "citizen":"https://www.uscis.gov/citizenship",
 "cdl":"https://www.fmcsa.dot.gov/registration/commercial-drivers-license",
 "dgsprep":"https://www.osym.gov.tr",
 "ehliyetsinav":"https://www.meb.gov.tr",
 "ekpssprep":"https://www.osym.gov.tr",
 "kpssales":"https://www.osym.gov.tr",
 "yds":"https://www.osym.gov.tr",
 "quduratprep":"https://etec.gov.sa",
 "realestateprep":"https://www.hud.gov",
 "ielts":"https://ielts.org",
 "nclexrn":"https://www.ncsbn.org/nclex.htm",
 "pmpprep":"https://www.pmi.org/certifications/project-management-pmp",
 "satprep":"https://satsuite.collegeboard.org/sat",
 "securityplusprep":"https://www.comptia.org/certifications/security",
 "series7series63":"https://www.finra.org/registration-exams-ce/qualification-exams",
 "ykstytdeneme":"https://www.osym.gov.tr",
 "awscloudpractitioner":"https://aws.amazon.com/certification/certified-cloud-practitioner/",
}
DISCLAIMER="This app does not represent a government entity and is not affiliated with any government agency or exam authority."
GOV_RE=re.compile(r'\b(government|gov\.|USCIS|HUD|EPA|CFPB|Department of|ministry|ÖSYM|OSYM|MEB|official exam|licen[cs]e exam|citizenship test|ASVAB|CDL|KPSS|DGS|YDS|ehliyet|Qudurat|real estate license)\b',re.I)
def session():
 from google.oauth2 import service_account
 from google.auth.transport.requests import AuthorizedSession
 info=json.loads(os.environ["PLAY_SA_JSON"])
 creds=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
 return AuthorizedSession(creds)
def req(s,m,url,body=None):
 r=s.request(m,url,json=body,timeout=60)
 if r.status_code==429: print("HARD STOP 429"); os._exit(2)
 try: d=r.json() if r.text else {}
 except: d={"raw":r.text[:200]}
 return r.status_code,d
def worked():
 data=json.loads(Path(".github/factory_apps.json").read_text())
 return [(s,p) for s,p in data["apps"] if p.startswith("com.roidnet.") and s not in EXCLUDE]
s=session(); flagged=[]; checked=0
for slug,pkg in worked():
 st,ed=req(s,"POST",f"{PB}/{pkg}/edits",{})
 if st!=200: continue
 eid=ed["id"]
 st,li=req(s,"GET",f"{PB}/{pkg}/edits/{eid}/listings")
 listings=li.get("listings",[]) if isinstance(li,dict) else []
 changed=False
 for x in listings:
  full=x.get("fullDescription") or ""
  if not full: continue
  checked+=1
  gov=bool(GOV_RE.search(full)) or slug in SOURCES
  has_src=bool(re.search(r'https?://[^\s)]*(\.gov|\.gov\.tr|officialasvab|uscis|osym|meb\.gov|etec\.gov|fmcsa|hud\.gov|ielts\.org|ncsbn\.org|pmi\.org|collegeboard\.org|comptia\.org|finra\.org|aws\.amazon\.com)',full,re.I))
  has_dis=bool(re.search(r'(does not represent a government|not affiliated with.{0,60}(government|exam|authority|agency)|temsil etmez|لا يمثل|غير تابع)',full,re.I|re.S))
  if gov and (not has_src or not has_dis):
   flagged.append((slug,pkg,x["language"],has_src,has_dis,len(full)))
   print("FLAG",slug,pkg,x["language"],"src",has_src,"disclaimer",has_dis,"len",len(full),flush=True)
   if MODE=="apply" and slug in SOURCES:
    add=""
    if not has_dis: add+=DISCLAIMER+"\n\n"
    if not has_src: add+=f"Official source: {SOURCES[slug]}\n\n"
    # insert after first paragraph
    parts=full.split("\n\n",1)
    new=parts[0]+"\n\n"+add+(parts[1] if len(parts)>1 else "")
    if len(new)>3900:
     new=new.replace("Terms of Use (EULA):","Terms:").replace("Privacy Policy:","Privacy:")
     new=re.sub(r"\n{3,}","\n\n",new).replace("\n\n","\n")
    while len(new)>3900:
     lines=new.split("\n")
     cand=[(len(l),i) for i,l in enumerate(lines) if i>2 and len(l)>40 and not any(k in l for k in ("government entity","Official source","roidnet.com/links"))]
     if not cand: break
     cand.sort(reverse=True); del lines[cand[0][1]]; new="\n".join(lines)
     print(" TRIMMED_LINE",cand[0][0],"now",len(new))
    if len(new)<=4000:
     st2,d2=req(s,"PUT",f"{PB}/{pkg}/edits/{eid}/listings/{x['language']}",{"language":x["language"],"title":x.get("title"),"shortDescription":x.get("shortDescription"),"fullDescription":new})
     print(" PUT",st2,flush=True); changed=changed or st2==200
    else: print(" SKIP_TOO_LONG",len(new))
 if MODE=="apply" and changed:
  st,d=req(s,"POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",{})
  print("COMMIT_SEND",slug,st,str(d)[:300],flush=True)
  if st!=200:
   # save unsent then pending send attempt
   st2,d2=req(s,"POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=true",{})
   print("COMMIT_NOT_SENT",slug,st2,str(d2)[:200],flush=True)
 else:
  req(s,"DELETE",f"{PB}/{pkg}/edits/{eid}")
print("CHECKED_LISTINGS",checked,"FLAGGED",len(flagged))
for f in flagged: print("FLAGGED_ROW",*f)
