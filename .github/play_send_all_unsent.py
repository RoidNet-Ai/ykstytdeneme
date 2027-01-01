#!/usr/bin/env python3
"""Audit/send unsent Play changes, worked com.roidnet.* apps only.
Audit: create edit, read details/listings/tracks, validate, delete edit.
Send: identical listing PUT (no content change) + validate + explicit
commit changesNotSentForReview=false + independent read-back. This sends
pending console/API changes without altering listing content.
External/client and percentagediscount.calculator excluded. 429 hard stop.
"""
import argparse, hashlib, json, os, re, sys
from pathlib import Path
EXCLUDE={"ttccoatings","wassel.delivery.order","wassel.delivery.order.admin","percentagediscount.calculator"}
def worked():
    data=json.loads(Path(".github/factory_apps.json").read_text())
    return {s:p for s,p in data["apps"] if p.startswith("com.roidnet.") and s not in EXCLUDE}
def sha(t): return hashlib.sha256((t or "").encode()).hexdigest()[:12]
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=["audit","send"],default="audit")
    ap.add_argument("--slugs",default=""); a=ap.parse_args()
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info=json.loads(os.environ["PLAY_SA_JSON"])
    creds=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
    s=AuthorizedSession(creds); PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
    def req(m,url,body=None):
        r=s.request(m,url,json=body,timeout=60)
        if r.status_code==429:
            print("HARD STOP play 429",flush=True); os._exit(2)
        try: d=r.json() if r.text else {}
        except Exception: d={"raw":r.text[:500]}
        return r.status_code,d
    apps=worked()
    if a.slugs.strip():
        want=[x.strip() for x in a.slugs.split(",") if x.strip()]
        apps={k:apps[k] for k in want if k in apps}
        print("FILTER",want,"matched",sorted(apps),flush=True)
    results=[]
    for slug,pkg in sorted(apps.items()):
        rec={"slug":slug,"package":pkg}
        st,ed=req("POST",f"{PB}/{pkg}/edits",{})
        if st!=200:
            rec.update(record=False,edit_status=st,error=str(ed)[:300]); results.append(rec)
            print("NO_RECORD",slug,st,flush=True); continue
        eid=ed["id"]; rec["record"]=True
        st,det=req("GET",f"{PB}/{pkg}/edits/{eid}/details")
        rec["details_status"]=st; rec["default_language"]=det.get("defaultLanguage")
        rec["contact_email"]=bool(det.get("contactEmail")); rec["contact_website"]=bool(det.get("contactWebsite")); rec["contact_phone"]=bool(det.get("contactPhone"))
        st,li=req("GET",f"{PB}/{pkg}/edits/{eid}/listings")
        listings=li.get("listings") or []
        rec["listing_locales"]=[x.get("language") for x in listings]
        rec["titles"]={x.get("language"):x.get("title") for x in listings}
        rec["desc_len"]={x.get("language"):len(x.get("fullDescription") or "") for x in listings}
        if slug=="realestateprep":
            rec["realestate_check"]={}
            for x in listings:
                t=x.get("fullDescription") or ""
                rec["realestate_check"][x.get("language")]={"len":len(t),"gov_links":len(re.findall(r"https?://[^\s)]*\.gov\b",t)),"disclaimer":bool(re.search(r"not affiliated|disclaimer|official source|غير تابع|إخلاء|المصدر الرسمي",t,re.I)),"subscription":bool(re.search(r"subscription|auto-renew|اشتراك|يتجدد",t,re.I)),"sha":sha(t)}
        st,tr=req("GET",f"{PB}/{pkg}/edits/{eid}/tracks/production")
        rels=tr.get("releases") or []
        rec["production_status"]=st
        rec["production"]=[{"name":r.get("name"),"status":r.get("status"),"versionCodes":r.get("versionCodes"),"userFraction":r.get("userFraction"),"notes_locales":[n.get("language") for n in (r.get("releaseNotes") or [])]} for r in rels]
        stv,dv=req("POST",f"{PB}/{pkg}/edits/{eid}:validate",{})
        rec["validate_status"]=stv
        if stv!=200: rec["validate_error"]=str(dv)[:600]
        print("AUDIT",slug,"prod",[(r.get("status"),r.get("versionCodes")) for r in rels],"validate",stv,"locales",rec["listing_locales"],flush=True)
        if a.mode=="send":
            if not rels:
                rec["send"]="skipped_no_production_release"
                req("DELETE",f"{PB}/{pkg}/edits/{eid}")
            elif stv!=200:
                rec["send"]="blocked_validate"
                req("DELETE",f"{PB}/{pkg}/edits/{eid}")
            else:
                # identical PUT default listing: creates sendable change, no content alteration
                target=next((x for x in listings if x.get("language")==rec["default_language"]), listings[0] if listings else None)
                if not target:
                    rec["send"]="skipped_no_listing"; req("DELETE",f"{PB}/{pkg}/edits/{eid}")
                else:
                    loc=target["language"]
                    stp,dp=req("PUT",f"{PB}/{pkg}/edits/{eid}/listings/{loc}",{"language":loc,"title":target.get("title"),"shortDescription":target.get("shortDescription"),"fullDescription":target.get("fullDescription")})
                    rec["identical_put_status"]=stp
                    stv2,dv2=req("POST",f"{PB}/{pkg}/edits/{eid}:validate",{})
                    rec["validate2_status"]=stv2
                    if stv2!=200:
                        rec["send"]="blocked_validate2"; rec["validate2_error"]=str(dv2)[:600]
                        req("DELETE",f"{PB}/{pkg}/edits/{eid}")
                    else:
                        stc,dc=req("POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",{})
                        rec["commit_send_status"]=stc; rec["commit_send_response"]=str(dc)[:600]
                        rec["send"]="sent" if stc==200 else "commit_failed"
                        print("SEND",slug,stc,str(dc)[:300],flush=True)
                        if stc!=200:
                            # preserve changes as unsent rather than losing edit, if Google forces console send
                            stt,dt=req("POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=true",{})
                            rec["commit_not_sent_status"]=stt; rec["commit_not_sent_response"]=str(dt)[:400]
                            print("SEND_FALLBACK_NOT_SENT",slug,stt,flush=True)
            # independent read-back
            st2,ed2=req("POST",f"{PB}/{pkg}/edits",{})
            if st2==200:
                eid2=ed2["id"]
                st3,tr2=req("GET",f"{PB}/{pkg}/edits/{eid2}/tracks/production")
                rec["readback_production"]=[{"name":r.get("name"),"status":r.get("status"),"versionCodes":r.get("versionCodes"),"notes_locales":[n.get("language") for n in (r.get("releaseNotes") or [])]} for r in (tr2.get("releases") or [])]
                st4,li2=req("GET",f"{PB}/{pkg}/edits/{eid2}/listings")
                rec["readback_desc_sha"]={x.get("language"):sha(x.get("fullDescription")) for x in (li2.get("listings") or [])}
                req("DELETE",f"{PB}/{pkg}/edits/{eid2}")
            print("READBACK",slug,rec.get("send"),rec.get("readback_production"),flush=True)
        else:
            req("DELETE",f"{PB}/{pkg}/edits/{eid}")
        results.append(rec)
    Path("play-send-all-report.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
    summary={"mode":a.mode,"total":len(results),"records":sum(1 for r in results if r.get("record")),"no_record":sum(1 for r in results if not r.get("record")),"validate_ok":sum(1 for r in results if r.get("validate_status")==200),"validate_fail":sum(1 for r in results if r.get("record") and r.get("validate_status")!=200),"production_draft":[r["slug"] for r in results if any(x.get("status")=="draft" for x in r.get("production",[]))],"no_production":[r["slug"] for r in results if r.get("record") and not r.get("production")],"sent":[r["slug"] for r in results if r.get("send")=="sent"],"send_failed":{r["slug"]:r.get("send") for r in results if r.get("send") and r.get("send")!="sent"}}
    print("SUMMARY",json.dumps(summary,ensure_ascii=False),flush=True)
    Path("play-send-all-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
