#!/usr/bin/env python3
"""airesumebuilder.atscv final store submission, guarded bundle
com.roidnet.airesumebuilder.atscv / Apple ID 6825751601.
Modes: inspect | prepare | submit | play | products.
prepare: version 1.2.0 AFTER_APPROVAL copyright, categories
Productivity/Business, age rating advertising, content rights,
EN+AR localizations from app-src/store/metadata.json, review notes,
screenshots 10/locale (6.9+6.5+iPad13), header+search placed,
group+4 subs (yearly 7d trial)+2 non-consumables bare pro_* IDs at
plan USD, EN+AR locs, review screenshots, availability verify.
submit: ONE review submission version+group+subs+IAPs, read back.
play: probe; absent -> exit 2 with manual item; present -> listings,
images, contact, Data Safety POST, products/base plans, production
1.2.0 code 7 explicit send changesNotSentForReview=false, read back.
products: Apple/Play/RC read-back table. 429 hard stop, no secrets printed.
"""
import os, sys, time, json, hashlib, glob, re
import jwt, requests
MODE=os.environ.get('MODE','inspect')
BUNDLE='com.roidnet.airesumebuilder.atscv'; APP_ID='6825751601'
VERSION='1.2.0'; BUILD='7'; SRC=os.environ.get('APP_SRC','app-src')
API='https://api.appstoreconnect.apple.com'
EDITABLE={'PREPARE_FOR_SUBMISSION','DEVELOPER_REJECTED','REJECTED','METADATA_REJECTED','INVALID_BINARY','WAITING_FOR_EXPORT_COMPLIANCE'}
PRIVACY='https://roidnet.com/links/app-privacy.html'; SUPPORT='https://roidnet.com'
EMAIL='info@roidnet.com'; PHONE='+905510185488'; COPYRIGHT='2026 RoidNet'
PRODUCTS={
 'pro_weekly':('sub','ONE_WEEK','3.99','Pro Weekly','برو أسبوعي'),
 'pro_monthly':('sub','ONE_MONTH','7.99','Pro Monthly','برو شهري'),
 'pro_yearly':('sub','ONE_YEAR','34.99','Pro Yearly','برو سنوي'),
 'pro_yearly_discount':('sub','ONE_YEAR','24.99','Pro Yearly Offer','عرض برو السنوي'),
 'pro_lifetime':('iap',None,'49.99','Pro Lifetime','برو مدى الحياة'),
 'pro_lifetime_discount':('iap',None,'34.99','Pro Lifetime Offer','عرض برو مدى الحياة')}
DESC={'en-US':'All templates, AI writing, no ads.',
 'ar-SA':'كل القوالب، ذكاء اصطناعي، بلا إعلانات.'}
def apple_pid(pid): return BUNDLE+'.'+pid
FAIL=[]
def token():
    now=int(time.time())
    return jwt.encode({'iss':os.environ['ASC_ISSUER_ID'],'iat':now,'exp':now+900,'aud':'appstoreconnect-v1'},
        os.environ['ASC_KEY_P8'].strip(),algorithm='ES256',headers={'kid':os.environ['ASC_KEY_ID'],'typ':'JWT'})
def call(method,path,body=None,quiet=False,**params):
    h={'Authorization':'Bearer '+token()}
    if body is not None: h['Content-Type']='application/json'
    r=requests.request(method,API+path,headers=h,params=params,json=body,timeout=180)
    try: d=r.json() if r.content else {}
    except Exception: d={'raw':r.text[:500]}
    if not quiet or r.status_code>=300: print(method,path,'->',r.status_code,flush=True)
    if r.status_code>=300: print(json.dumps(d)[:3000],flush=True)
    if r.status_code==429: print('429 HARD STOP'); sys.exit(3)
    return r.status_code,d
def getall(path,**params):
    out,url,first=[],path,True
    while url:
        if first: _,d=call('GET',url,quiet=True,**params); first=False
        else:
            r=requests.get(url,headers={'Authorization':'Bearer '+token()},timeout=180)
            if r.status_code==429: print('429 HARD STOP'); sys.exit(3)
            d=r.json() if r.content else {}
        out+=d.get('data',[]) if isinstance(d.get('data'),list) else []
        url=(d.get('links') or {}).get('next')
    return out
def upload_parts(ops,data):
    for op in ops or []:
        headers={h['name']:h['value'] for h in op.get('requestHeaders',[])}
        r=requests.request(op['method'],op['url'],data=data[op['offset']:op['offset']+op['length']],headers=headers,timeout=300)
        if r.status_code>=300: raise RuntimeError(f"upload part {r.status_code} {r.text[:300]}")
def load_meta():
    with open(os.path.join(SRC,'store/metadata.json')) as f: return json.load(f)
def guard_app():
    apps=getall('/v1/apps',**{'filter[bundleId]':BUNDLE})
    assert len(apps)==1,f'identity guard {len(apps)} apps'
    assert apps[0]['id']==APP_ID,f"identity guard {apps[0]['id']}"
    print('APP',APP_ID,apps[0]['attributes'].get('name'),'primaryLocale=',apps[0]['attributes'].get('primaryLocale'))
    return APP_ID
def editable_version(app):
    ver=None
    for v in getall(f'/v1/apps/{app}/appStoreVersions',**{'filter[platform]':'IOS','limit':20}):
        a=v['attributes']
        print('VERSION',a.get('versionString'),a.get('appStoreState'),'releaseType=',a.get('releaseType'),'copyright=',a.get('copyright'),v['id'])
        if a.get('appStoreState') in EDITABLE and ver is None: ver=v
    return ver
def territories(): return [t['id'] for t in getall('/v1/territories',**{'limit':200})]
def prepare_version(app,ver):
    va=ver['attributes']; attrs={}
    if va.get('versionString')!=VERSION: attrs['versionString']=VERSION
    if va.get('releaseType')!='AFTER_APPROVAL': attrs['releaseType']='AFTER_APPROVAL'
    if va.get('copyright')!=COPYRIGHT: attrs['copyright']=COPYRIGHT
    if attrs:
        st,d=call('PATCH',f"/v1/appStoreVersions/{ver['id']}",{'data':{'type':'appStoreVersions','id':ver['id'],'attributes':attrs}})
        assert st<300,'version patch failed'; print('VERSION_PATCHED',attrs)
    st,d=call('GET',f'/v1/apps/{app}',quiet=True)
    cr=(d.get('data') or {}).get('attributes',{}).get('contentRightsDeclaration')
    print('CONTENT_RIGHTS before',cr)
    if cr!='DOES_NOT_USE_THIRD_PARTY_CONTENT':
        st,d=call('PATCH',f'/v1/apps/{app}',{'data':{'type':'apps','id':app,'attributes':{'contentRightsDeclaration':'DOES_NOT_USE_THIRD_PARTY_CONTENT'}}})
        print('CONTENT_RIGHTS patch ->',st)
        if st>=300: FAIL.append('content rights')
    st,d=call('GET',f'/v1/apps/{app}',quiet=True)
    print('CONTENT_RIGHTS after',(d.get('data') or {}).get('attributes',{}).get('contentRightsDeclaration'))
def prepare_app_info(app,meta):
    for ai in getall(f'/v1/apps/{app}/appInfos',**{'limit':10}):
        print('APPINFO',ai['id'],json.dumps(ai['attributes'])[:400])
        _,cat=call('GET',f"/v1/appInfos/{ai['id']}/primaryCategory",quiet=True)
        _,cat2=call('GET',f"/v1/appInfos/{ai['id']}/secondaryCategory",quiet=True)
        prim=(cat.get('data') or {}).get('id'); sec=(cat2.get('data') or {}).get('id')
        print(' CATEGORIES before',prim,sec)
        if prim!='PRODUCTIVITY' or sec!='BUSINESS':
            st,d=call('PATCH',f"/v1/appInfos/{ai['id']}",{'data':{'type':'appInfos','id':ai['id'],'relationships':{
                'primaryCategory':{'data':{'type':'appCategories','id':'PRODUCTIVITY'}},
                'secondaryCategory':{'data':{'type':'appCategories','id':'BUSINESS'}}}}})
            print(' CATEGORIES patch ->',st)
            if st>=300: FAIL.append('categories')
        _,cat=call('GET',f"/v1/appInfos/{ai['id']}/primaryCategory",quiet=True)
        _,cat2=call('GET',f"/v1/appInfos/{ai['id']}/secondaryCategory",quiet=True)
        print(' CATEGORIES after',(cat.get('data') or {}).get('id'),(cat2.get('data') or {}).get('id'))
        st,ard=call('GET',f"/v1/appInfos/{ai['id']}/ageRatingDeclaration",quiet=True)
        decl=ard.get('data')
        if decl:
            print(' AGE_RATING before',json.dumps(decl['attributes'])[:700])
            want={'advertising':True,'ageAssurance':False,'gambling':False,'lootBox':False,
             'messagingAndChat':False,'parentalControls':False,'sharedLocation':False,
             'socialMedia':False,'socialMediaAgeRestricted':False,'unrestrictedWebAccess':False,
             'userGeneratedContent':False,'healthOrWellnessTopics':False}
            for k in ('alcoholTobaccoOrDrugUseOrReferences','contests','datingAndRelationships',
             'gamblingSimulated','gunsOrOtherWeapons','horrorOrFearThemes','matureOrSuggestiveThemes',
             'medicalOrTreatmentInformation','profanityOrCrudeHumor','sexualContentGraphicAndNudity',
             'sexualContentOrNudity','violenceCartoonOrFantasy','violenceRealistic',
             'violenceRealisticProlongedGraphicOrSadistic'): want[k]='NONE'
            attrs={k:v for k,v in want.items() if k in decl['attributes']}
            for attempt in range(12):
                st,d=call('PATCH',f"/v1/ageRatingDeclarations/{decl['id']}",
                    {'data':{'type':'ageRatingDeclarations','id':decl['id'],'attributes':attrs}})
                if st<400: break
                err=(d.get('errors') or [{}])[0]
                m=re.search(r"attribute '([^']+)'\. Expected a (BOOLEAN|STRING)",err.get('detail') or '')
                if not m: FAIL.append('age rating'); break
                attrs[m.group(1)]=False if m.group(2)=='BOOLEAN' else 'NONE'
            st,ard=call('GET',f"/v1/appInfos/{ai['id']}/ageRatingDeclaration",quiet=True)
            print(' AGE_RATING after',json.dumps((ard.get('data') or {}).get('attributes'))[:700])
        locs={l['attributes']['locale']:l for l in getall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations",**{'limit':50})}
        for loc,t in meta['apple']['locales'].items():
            attrs={'name':t['name'],'subtitle':t['subtitle'],'privacyPolicyUrl':PRIVACY}
            if loc in locs:
                st,d=call('PATCH',f"/v1/appInfoLocalizations/{locs[loc]['id']}",
                    {'data':{'type':'appInfoLocalizations','id':locs[loc]['id'],'attributes':attrs}})
                if st>=400:
                    attrs2={k:v for k,v in attrs.items() if k!='name'}
                    st,d=call('PATCH',f"/v1/appInfoLocalizations/{locs[loc]['id']}",
                        {'data':{'type':'appInfoLocalizations','id':locs[loc]['id'],'attributes':attrs2}})
                    print(' APPINFO_LOC name kept existing',loc)
            else:
                st,d=call('POST','/v1/appInfoLocalizations',{'data':{'type':'appInfoLocalizations',
                    'attributes':dict(attrs,locale=loc),
                    'relationships':{'appInfo':{'data':{'type':'appInfos','id':ai['id']}}}}})
            print(' APPINFO_LOC',loc,st)
            if st>=400: FAIL.append(f'appInfo loc {loc}')
def prepare_version_locs(ver,meta):
    locs={l['attributes']['locale']:l for l in getall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",**{'limit':50})}
    out={}
    for loc,t in meta['apple']['locales'].items():
        attrs={'description':t['description'],'keywords':t['keywords'],
         'promotionalText':t['promotionalText'],'supportUrl':SUPPORT,'marketingUrl':SUPPORT}
        if loc in locs:
            st,d=call('PATCH',f"/v1/appStoreVersionLocalizations/{locs[loc]['id']}",
                {'data':{'type':'appStoreVersionLocalizations','id':locs[loc]['id'],
                         'attributes':dict(attrs,whatsNew=t['whatsNew'])}})
            if st>=400:
                st,d=call('PATCH',f"/v1/appStoreVersionLocalizations/{locs[loc]['id']}",
                    {'data':{'type':'appStoreVersionLocalizations','id':locs[loc]['id'],'attributes':attrs}})
                print(' VLOC whatsNew rejected, set without',loc,st)
            out[loc]=locs[loc]['id']
        else:
            st,d=call('POST','/v1/appStoreVersionLocalizations',{'data':{'type':'appStoreVersionLocalizations',
                'attributes':dict(attrs,locale=loc,whatsNew=t['whatsNew']),
                'relationships':{'appStoreVersion':{'data':{'type':'appStoreVersions','id':ver['id']}}}}})
            if st>=400:
                st,d=call('POST','/v1/appStoreVersionLocalizations',{'data':{'type':'appStoreVersionLocalizations',
                    'attributes':dict(attrs,locale=loc),
                    'relationships':{'appStoreVersion':{'data':{'type':'appStoreVersions','id':ver['id']}}}}})
                print(' VLOC whatsNew rejected, created without',loc,st)
            out[loc]=(d.get('data') or {}).get('id')
        print(' VLOC',loc,out[loc])
        if not out[loc]: FAIL.append(f'version loc {loc}')
    return out
def prepare_review_detail(ver):
    notes=open(os.path.join(SRC,'store/app_review_notes.txt')).read().strip()
    st,rd=call('GET',f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail",quiet=True)
    data=rd.get('data')
    attrs={'notes':notes,'contactFirstName':'Muhammad','contactLastName':'RoidNet',
     'contactEmail':EMAIL,'contactPhone':PHONE,'demoAccountRequired':False}
    if data:
        for k in ('contactFirstName','contactLastName'):
            if data['attributes'].get(k): attrs[k]=data['attributes'][k]
        st,d=call('PATCH',f"/v1/appStoreReviewDetails/{data['id']}",
            {'data':{'type':'appStoreReviewDetails','id':data['id'],'attributes':attrs}})
    else:
        st,d=call('POST','/v1/appStoreReviewDetails',{'data':{'type':'appStoreReviewDetails',
            'attributes':attrs,'relationships':{'appStoreVersion':{'data':{'type':'appStoreVersions','id':ver['id']}}}}})
    print('REVIEW_DETAIL ->',st,'notes_len',len(notes))
    if st>=400: FAIL.append('review detail')
    st,rd=call('GET',f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail",quiet=True)
    rda=(rd.get('data') or {}).get('attributes') or {}
    print('REVIEW_DETAIL readback notes_len',len(rda.get('notes') or ''),'contact',rda.get('contactEmail'),rda.get('contactPhone'))
def prepare_screenshots(vlocs):
    plan=[('APP_IPHONE_67','apple-6.9'),('APP_IPHONE_65','apple-6.5'),('APP_IPAD_PRO_3GEN_129','apple-ipad-13')]
    for loc,dirloc in (('en-US','en'),('ar-SA','ar')):
        loc_id=vlocs.get(loc)
        if not loc_id: continue
        sets={s['attributes'].get('screenshotDisplayType'):s for s in
              getall(f'/v1/appStoreVersionLocalizations/{loc_id}/appScreenshotSets',**{'limit':50})}
        for dtype,folder in plan:
            files=sorted(glob.glob(os.path.join(SRC,'store/images',folder,dirloc,'*.png')))
            assert len(files)==10,(folder,dirloc,len(files))
            if dtype in sets:
                set_id=sets[dtype]['id']
                existing=getall(f'/v1/appScreenshotSets/{set_id}/appScreenshots',**{'limit':50})
                complete=[s for s in existing if (s['attributes'].get('assetDeliveryState') or {}).get('state')=='COMPLETE']
                names=sorted(s['attributes'].get('fileName') for s in complete)
                want=sorted(f'{loc}-{dtype}-{i:02d}.png' for i in range(1,11))
                if len(complete)==10 and names==want:
                    print(' SHOTS already complete',loc,dtype); continue
                for old in existing: call('DELETE',f"/v1/appScreenshots/{old['id']}",quiet=True)
            else:
                st,d=call('POST','/v1/appScreenshotSets',{'data':{'type':'appScreenshotSets',
                    'attributes':{'screenshotDisplayType':dtype},
                    'relationships':{'appStoreVersionLocalization':{'data':{'type':'appStoreVersionLocalizations','id':loc_id}}}}})
                assert st<400,d; set_id=d['data']['id']
            ids=[]
            for i,f in enumerate(files,1):
                data=open(f,'rb').read(); name=f'{loc}-{dtype}-{i:02d}.png'
                st,d=call('POST','/v1/appScreenshots',{'data':{'type':'appScreenshots',
                    'attributes':{'fileName':name,'fileSize':len(data)},
                    'relationships':{'appScreenshotSet':{'data':{'type':'appScreenshotSets','id':set_id}}}}},quiet=True)
                assert st<400,(f,d); sid=d['data']['id']
                upload_parts(d['data']['attributes'].get('uploadOperations'),data)
                st,d=call('PATCH',f'/v1/appScreenshots/{sid}',{'data':{'type':'appScreenshots','id':sid,
                    'attributes':{'uploaded':True,'sourceFileChecksum':hashlib.md5(data).hexdigest()}}},quiet=True)
                assert st<400,(f,d); ids.append(sid)
            st,d=call('PATCH',f'/v1/appScreenshotSets/{set_id}/relationships/appScreenshots',
                {'data':[{'type':'appScreenshots','id':i} for i in ids]},quiet=True)
            print(' SHOTS uploaded',loc,dtype,len(ids),'order',st)
def prepare_creative(app,vlocs):
    st,d=call('GET',f'/v1/apps/{app}/assetLibrary',quiet=True)
    lib=(d.get('data') or {}).get('id'); print('ASSET_LIBRARY',lib)
    if not lib: FAIL.append('asset library'); return
    for loc,dirloc in (('en-US','en'),('ar-SA','ar')):
        loc_id=vlocs.get(loc)
        if not loc_id: continue
        existing={p['attributes'].get('placementType'):p for p in
                  getall(f'/v1/appStoreVersionLocalizations/{loc_id}/placements',**{'limit':50})}
        for ptype,key in (('PRODUCT_PAGE_HEADER_ASSET','header'),('APP_STORE_SEARCH_RESULTS_ASSET','search')):
            path=os.path.join(SRC,f'store/images/apple-{key}-{dirloc}.png')
            data=open(path,'rb').read(); fname=f'airesumebuilder-{dirloc}-{key}.png'; iid=None
            for im in getall(f'/v1/appAssetLibraries/{lib}/images',**{'limit':100}):
                if im['attributes'].get('fileName')==fname:
                    iid=im['id']; print(' CREATIVE reuse',loc,key,iid,im['attributes'].get('state')); break
            if not iid:
                st,d=call('POST','/v1/appAssetLibraryImages',{'data':{'type':'appAssetLibraryImages',
                    'attributes':{'fileName':fname,'fileSize':len(data),'category':'CREATIVE_ASSETS'},
                    'relationships':{'assetLibrary':{'data':{'type':'appAssetLibraries','id':lib}}}}})
                assert st<400,d; iid=d['data']['id']
                upload_parts(d['data']['attributes'].get('uploadOperations'),data)
                call('PATCH',f'/v1/appAssetLibraryImages/{iid}',
                    {'data':{'type':'appAssetLibraryImages','id':iid,'attributes':{'uploaded':True}}},quiet=True)
                for _ in range(30):
                    st,g=call('GET',f'/v1/appAssetLibraryImages/{iid}',quiet=True)
                    state=g['data']['attributes'].get('state')
                    print(' CREATIVE_STATE',loc,key,iid,state)
                    if state in ('PREPARE_FOR_SUBMISSION','APPROVED','READY_FOR_REVIEW','WAITING_FOR_REVIEW','IN_REVIEW'): break
                    if state in ('UPLOAD_FAILED','REJECTED','INVALID'):
                        FAIL.append(f'creative {loc} {key} {state}'); break
                    time.sleep(10)
            if ptype in existing:
                st,pd=call('GET',f"/v1/appAssetLibraryPlacements/{existing[ptype]['id']}/image",quiet=True)
                if (pd.get('data') or {}).get('id')==iid:
                    print(' PLACEMENT already',loc,ptype,iid); continue
                st,_=call('DELETE',f"/v1/appAssetLibraryPlacements/{existing[ptype]['id']}")
                print(' PLACEMENT old deleted',loc,ptype,st)
            st,d=call('POST','/v1/appAssetLibraryPlacements',{'data':{'type':'appAssetLibraryPlacements',
                'attributes':{'placementType':ptype},
                'relationships':{'appStoreVersionLocalization':{'data':{'type':'appStoreVersionLocalizations','id':loc_id}},
                                 'image':{'data':{'type':'appAssetLibraryImages','id':iid}}}}})
            print(' PLACED',loc,ptype,st,(d.get('data') or {}).get('id'))
            if st>=400: FAIL.append(f'placement {loc} {ptype}')
def review_image():
    for cand in ('store/images/paywall-en.png','store/images/apple-6.9/en/01.png'):
        p=os.path.join(SRC,cand)
        if os.path.exists(p): print('REVIEW_IMAGE',cand); return open(p,'rb').read()
    raise SystemExit('no review image')
def upload_review_shot(kind,rel,rel_type,rid,img,get_path):
    st,cur=call('GET',get_path,quiet=True); curd=cur.get('data')
    if curd and (curd['attributes'].get('assetDeliveryState') or {}).get('state')=='COMPLETE':
        print(' REVIEW_SHOT already',kind,rid); return
    if curd: call('DELETE',f'/v1/{kind}/{curd["id"]}',quiet=True)
    st,d=call('POST',f'/v1/{kind}',{'data':{'type':kind,
        'attributes':{'fileName':'paywall-review.png','fileSize':len(img)},
        'relationships':{rel:{'data':{'type':rel_type,'id':rid}}}}})
    if st>=400: FAIL.append(f'review shot {rid}'); return
    sid=d['data']['id']; upload_parts(d['data']['attributes'].get('uploadOperations'),img)
    st,d=call('PATCH',f'/v1/{kind}/{sid}',{'data':{'type':kind,'id':sid,
        'attributes':{'uploaded':True,'sourceFileChecksum':hashlib.md5(img).hexdigest()}}})
    print(' REVIEW_SHOT uploaded',kind,rid,st)
def sub_usa_price(sid):
    st,d=call('GET',f'/v1/subscriptions/{sid}/prices',quiet=True,
        **{'filter[territory]':'USA','limit':10,'include':'subscriptionPricePoint'})
    inc={i['id']:i for i in d.get('included') or []}
    for row in d.get('data') or []:
        pp=(((row.get('relationships') or {}).get('subscriptionPricePoint') or {}).get('data') or {})
        if pp.get('id') in inc: return inc[pp['id']]['attributes'].get('customerPrice')
    return None
def iap_usa_price(iid):
    st,d=call('GET',f'/v2/inAppPurchases/{iid}/iapPriceSchedule',quiet=True)
    sched=d.get('data')
    if not sched: return None
    st,d=call('GET',f"/v1/inAppPurchasePriceSchedules/{sched['id']}/manualPrices",quiet=True,
        **{'limit':50,'include':'inAppPurchasePricePoint,territory'})
    inc={i['id']:i for i in d.get('included') or []}
    for row in d.get('data') or []:
        terr=(((row.get('relationships') or {}).get('territory') or {}).get('data') or {}).get('id')
        pp=(((row.get('relationships') or {}).get('inAppPurchasePricePoint') or {}).get('data') or {}).get('id')
        if terr in (None,'USA') and pp in inc: return inc[pp]['attributes'].get('customerPrice')
    return None
def prepare_products(app):
    terr=territories(); print('TERRITORIES total',len(terr)); img=review_image()
    groups=getall(f'/v1/apps/{app}/subscriptionGroups',**{'limit':50})
    if groups: group=groups[0]; print('GROUP existing',group['id'],group['attributes'].get('referenceName'))
    else:
        st,d=call('POST','/v1/subscriptionGroups',{'data':{'type':'subscriptionGroups',
            'attributes':{'referenceName':'Pro'},
            'relationships':{'app':{'data':{'type':'apps','id':app}}}}})
        assert st<400,d; group=d['data']; print('GROUP created',group['id'])
    gid=group['id']
    glocs={l['attributes']['locale'] for l in getall(f'/v1/subscriptionGroups/{gid}/subscriptionGroupLocalizations',**{'limit':50})}
    for loc,name in (('en-US','Pro'),('ar-SA','برو')):
        if loc not in glocs:
            st,d=call('POST','/v1/subscriptionGroupLocalizations',{'data':{'type':'subscriptionGroupLocalizations',
                'attributes':{'locale':loc,'name':name},
                'relationships':{'subscriptionGroup':{'data':{'type':'subscriptionGroups','id':gid}}}}})
            print(' GROUP_LOC',loc,st)
    subs={s['attributes']['productId']:s for s in getall(f'/v1/subscriptionGroups/{gid}/subscriptions',**{'limit':50})}
    # bare pro_yearly_discount was created before duplicate-ID discovery; remove it so all Apple IDs are prefixed
    bare=subs.get('pro_yearly_discount')
    if bare:
        st,d=call('DELETE',f"/v1/subscriptions/{bare['id']}")
        print('BARE_DISCOUNT_DELETE',st)
        if st<400: subs.pop('pro_yearly_discount',None)
        else: FAIL.append('bare discount delete')
    print('existing subs',sorted(subs))
    for pid,(kind,period,usd,en,ar) in PRODUCTS.items():
        if kind!='sub': continue
        sub=subs.get(apple_pid(pid))
        if not sub:
            st,d=call('POST','/v1/subscriptions',{'data':{'type':'subscriptions',
                'attributes':{'name':en,'productId':apple_pid(pid),'subscriptionPeriod':period,'groupLevel':1,'familySharable':False},
                'relationships':{'group':{'data':{'type':'subscriptionGroups','id':gid}}}}})
            if st>=400: print('SUB_CREATE_FAILED',apple_pid(pid),st); FAIL.append(f'sub create {pid}'); continue
            sub=d['data']
        sid=sub['id']; print('SUB',pid,sid,sub['attributes'].get('state'))
        locs={l['attributes']['locale'] for l in getall(f'/v1/subscriptions/{sid}/subscriptionLocalizations',**{'limit':50})}
        for loc,name in (('en-US',en),('ar-SA',ar)):
            if loc not in locs:
                st,d=call('POST','/v1/subscriptionLocalizations',{'data':{'type':'subscriptionLocalizations',
                    'attributes':{'locale':loc,'name':name,'description':DESC[loc]},
                    'relationships':{'subscription':{'data':{'type':'subscriptions','id':sid}}}}})
                print(' SUB_LOC',pid,loc,st)
        st,av=call('GET',f'/v1/subscriptions/{sid}/subscriptionAvailability',quiet=True)
        need=True
        if av.get('data'):
            cur=getall(f"/v1/subscriptionAvailabilities/{av['data']['id']}/availableTerritories",**{'limit':200})
            print(' SUB_AVAIL',pid,len(cur)); need=len(cur)<len(terr)
        if need:
            st,d=call('POST','/v1/subscriptionAvailabilities',{'data':{'type':'subscriptionAvailabilities',
                'attributes':{'availableInNewTerritories':True},
                'relationships':{'subscription':{'data':{'type':'subscriptions','id':sid}},
                 'availableTerritories':{'data':[{'type':'territories','id':t} for t in terr]}}}})
            print(' SUB_AVAIL_POST',pid,st)
        usa=sub_usa_price(sid); print(' SUB_USA_PRICE',pid,usa,'plan',usd)
        if usa!=usd:
            points=getall(f'/v1/subscriptions/{sid}/pricePoints',**{'filter[territory]':'USA','limit':200})
            point=next((p for p in points if p['attributes'].get('customerPrice')==usd),None)
            if point:
                st,d=call('POST','/v1/subscriptionPrices',{'data':{'type':'subscriptionPrices',
                    'attributes':{'preserveCurrentPrice':False},
                    'relationships':{'subscription':{'data':{'type':'subscriptions','id':sid}},
                     'subscriptionPricePoint':{'data':{'type':'subscriptionPricePoints','id':point['id']}}}}})
                print(' SUB_PRICE_POST',pid,st)
                if st>=400: FAIL.append(f'sub price {pid}')
            else: print(' SUB_PRICE_POINT_NOT_FOUND',pid,usd); FAIL.append(f'sub price point {pid}')
        # Equalize price to all available territories (availability 175
        # with USA-only price leaves sub MISSING_METADATA).
        rows=getall(f'/v1/subscriptions/{sid}/prices',**{'limit':200,'include':'subscriptionPricePoint'})
        print(' SUB_PRICE_ROWS',pid,len(rows),'usa_now',sub_usa_price(sid))
        if len(rows)<len(terr):
            points=getall(f'/v1/subscriptions/{sid}/pricePoints',**{'filter[territory]':'USA','limit':200})
            point=next((pp for pp in points if pp['attributes'].get('customerPrice')==usd),None)
            if point:
                eq=getall(f"/v1/subscriptionPricePoints/{point['id']}/equalizations",**{'limit':200})
                have=set()
                for row in rows:
                    ppid=(((row.get('relationships') or {}).get('subscriptionPricePoint') or {}).get('data') or {}).get('id')
                    if ppid: have.add(ppid)
                done=0
                for e in eq:
                    if e['id'] in have: continue
                    st2,d2=call('POST','/v1/subscriptionPrices',{'data':{'type':'subscriptionPrices',
                        'attributes':{'preserveCurrentPrice':False},
                        'relationships':{'subscription':{'data':{'type':'subscriptions','id':sid}},
                         'subscriptionPricePoint':{'data':{'type':'subscriptionPricePoints','id':e['id']}}}}},quiet=True)
                    if st2<300: done+=1
                    else: print('  equalize fail',pid,st2,json.dumps(d2)[:300]); break
                    time.sleep(0.2)
                print(' SUB_EQUALIZED',pid,done,'rows_now',len(getall(f'/v1/subscriptions/{sid}/prices',**{'limit':200})))
        if pid=='pro_yearly':
            offers=getall(f'/v1/subscriptions/{sid}/introductoryOffers',**{'limit':200})
            print(' INTRO_OFFERS existing',len(offers))
            if not any(o['attributes'].get('offerMode')=='FREE_TRIAL' and o['attributes'].get('duration')=='ONE_WEEK' for o in offers):
                st,d=call('POST','/v1/subscriptionIntroductoryOffers',{'data':{'type':'subscriptionIntroductoryOffers',
                    'attributes':{'duration':'ONE_WEEK','offerMode':'FREE_TRIAL','numberOfPeriods':1},
                    'relationships':{'subscription':{'data':{'type':'subscriptions','id':sid}}}}})
                print(' INTRO_TRIAL global ->',st)
                if st>=400:
                    ok=0
                    for t in terr:
                        st2,d2=call('POST','/v1/subscriptionIntroductoryOffers',{'data':{'type':'subscriptionIntroductoryOffers',
                            'attributes':{'duration':'ONE_WEEK','offerMode':'FREE_TRIAL','numberOfPeriods':1},
                            'relationships':{'subscription':{'data':{'type':'subscriptions','id':sid}},
                                             'territory':{'data':{'type':'territories','id':t}}}}},quiet=True)
                        if st2<400: ok+=1
                        else: print('  trial fail',t,st2,json.dumps(d2)[:400]); break
                        time.sleep(0.35)
                    print(' INTRO_TRIAL territories ok',ok,'/',len(terr))
                    if ok<len(terr): FAIL.append('intro trial')
            print(' INTRO_OFFERS after',len(getall(f'/v1/subscriptions/{sid}/introductoryOffers',**{'limit':200})))
        upload_review_shot('subscriptionAppStoreReviewScreenshots','subscription','subscriptions',sid,img,
            f'/v1/subscriptions/{sid}/appStoreReviewScreenshot')
    iaps={i['attributes']['productId']:i for i in getall(f'/v1/apps/{app}/inAppPurchasesV2',**{'limit':50})}
    print('existing iaps',sorted(iaps))
    for pid,(kind,period,usd,en,ar) in PRODUCTS.items():
        if kind!='iap': continue
        iap=iaps.get(apple_pid(pid))
        if not iap:
            st,d=call('POST','/v2/inAppPurchases',{'data':{'type':'inAppPurchases',
                'attributes':{'name':en,'productId':apple_pid(pid),'inAppPurchaseType':'NON_CONSUMABLE','familySharable':False},
                'relationships':{'app':{'data':{'type':'apps','id':app}}}}})
            if st>=400: print('IAP_CREATE_FAILED',apple_pid(pid),st); FAIL.append(f'iap create {pid}'); continue
            iap=d['data']
        iid=iap['id']; print('IAP',pid,iid,iap['attributes'].get('state'))
        locs={l['attributes']['locale'] for l in getall(f'/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations',**{'limit':50})}
        for loc,name in (('en-US',en),('ar-SA',ar)):
            if loc not in locs:
                st,d=call('POST','/v1/inAppPurchaseLocalizations',{'data':{'type':'inAppPurchaseLocalizations',
                    'attributes':{'locale':loc,'name':name,'description':DESC[loc]},
                    'relationships':{'inAppPurchaseV2':{'data':{'type':'inAppPurchases','id':iid}}}}})
                print(' IAP_LOC',pid,loc,st)
        st,av=call('GET',f'/v2/inAppPurchases/{iid}/inAppPurchaseAvailability',quiet=True)
        need=True
        if av.get('data'):
            cur=getall(f"/v1/inAppPurchaseAvailabilities/{av['data']['id']}/availableTerritories",**{'limit':200})
            print(' IAP_AVAIL',pid,len(cur)); need=len(cur)<len(terr)
        if need:
            st,d=call('POST','/v1/inAppPurchaseAvailabilities',{'data':{'type':'inAppPurchaseAvailabilities',
                'attributes':{'availableInNewTerritories':True},
                'relationships':{'inAppPurchase':{'data':{'type':'inAppPurchases','id':iid}},
                 'availableTerritories':{'data':[{'type':'territories','id':t} for t in terr]}}}})
            print(' IAP_AVAIL_POST',pid,st)
        usa=iap_usa_price(iid); print(' IAP_USA_PRICE',pid,usa,'plan',usd)
        if usa!=usd:
            points=getall(f'/v2/inAppPurchases/{iid}/pricePoints',**{'filter[territory]':'USA','limit':200})
            point=next((p for p in points if p['attributes'].get('customerPrice')==usd),None)
            if point:
                st,d=call('POST','/v1/inAppPurchasePriceSchedules',{'data':{'type':'inAppPurchasePriceSchedules',
                    'relationships':{'inAppPurchase':{'data':{'type':'inAppPurchases','id':iid}},
                     'baseTerritory':{'data':{'type':'territories','id':'USA'}},
                     'manualPrices':{'data':[{'type':'inAppPurchasePrices','id':'${newprice}'}]}}},
                 'included':[{'type':'inAppPurchasePrices','id':'${newprice}',
                    'attributes':{'startDate':None},
                    'relationships':{'inAppPurchasePricePoint':{'data':{'type':'inAppPurchasePricePoints','id':point['id']}}}}]})
                print(' IAP_PRICE_POST',pid,st)
                if st>=400: FAIL.append(f'iap price {pid}')
            else: print(' IAP_PRICE_POINT_NOT_FOUND',pid,usd); FAIL.append(f'iap price point {pid}')
        print(' IAP_USA_PRICE after',pid,iap_usa_price(iid))
        upload_review_shot('inAppPurchaseAppStoreReviewScreenshots','inAppPurchaseV2','inAppPurchases',iid,img,
            f'/v2/inAppPurchases/{iid}/appStoreReviewScreenshot')
def app_price_free(app):
    st,d=call('GET',f'/v1/apps/{app}/appPriceSchedule',quiet=True)
    sched=(d.get('data') or {}).get('id')
    manual=getall(f'/v1/appPriceSchedules/{sched}/manualPrices',**{'limit':50}) if sched else []
    print('APP_PRICE_SCHEDULE',st,sched,'manual',len(manual))
    if sched and manual: return
    pts=getall(f'/v1/apps/{app}/appPricePoints',**{'filter[territory]':'USA','limit':200})
    free=[p for p in pts if str(p['attributes'].get('customerPrice')) in ('0','0.0','0.00')]
    print('APP_PRICE_POINTS_USA',len(pts),'free',len(free))
    if not free: FAIL.append('no free price point'); return
    st,d=call('POST','/v1/appPriceSchedules',{'data':{'type':'appPriceSchedules',
        'relationships':{'app':{'data':{'type':'apps','id':app}},
         'baseTerritory':{'data':{'type':'territories','id':'USA'}},
         'manualPrices':{'data':[{'type':'appPrices','id':'${price1}'}]}}},
     'included':[{'type':'appPrices','id':'${price1}','attributes':{'startDate':None},
        'relationships':{'appPricePoint':{'data':{'type':'appPricePoints','id':free[0]['id']}},
                         'territory':{'data':{'type':'territories','id':'USA'}}}}]})
    print('APP_PRICE_SCHEDULE_CREATED',st)
    if st>=400: FAIL.append('app price schedule')
def availability_verify(app):
    st,av=call('GET',f'/v1/apps/{app}/appAvailabilityV2',quiet=True)
    if st<300 and av.get('data'):
        tas=getall(f"/v2/appAvailabilities/{av['data']['id']}/territoryAvailabilities",**{'limit':200,'include':'territory'})
        avail=[t for t in tas if (t.get('attributes') or {}).get('available')]
        chn=[t for t in tas if (((t.get('relationships') or {}).get('territory') or {}).get('data') or {}).get('id')=='CHN']
        print('TERRITORIES total=',len(tas),'available=',len(avail),
              'CHN=',[(c['id'],(c.get('attributes') or {}).get('available')) for c in chn])
        missing=[t for t in tas if not (t.get('attributes') or {}).get('available')]
        non_chn=[t for t in missing if t not in chn]
        if non_chn: FAIL.append(f'availability {len(avail)}/{len(tas)} non-CHN missing {len(non_chn)}')
    else: print('TERRITORIES read failed',st); FAIL.append('availability read')
def collect_items(app,ver):
    items=[('appStoreVersion',ver['id'],ver['attributes'].get('versionString'))]
    for iap in getall(f'/v1/apps/{app}/inAppPurchasesV2',**{'limit':50}):
        pid=iap['attributes']['productId']
        print('IAP',pid,iap['attributes'].get('state'),'usa=',iap_usa_price(iap['id']))
        for iv in getall(f"/v2/inAppPurchases/{iap['id']}/versions",**{'limit':50}):
            print(' IAPVERSION',iv['id'],iv['attributes'].get('state'))
            if iv['attributes'].get('state') not in ('APPROVED','REJECTED'):
                items.append(('inAppPurchaseVersion',iv['id'],pid))
    for g in getall(f'/v1/apps/{app}/subscriptionGroups',**{'limit':50}):
        print('GROUP',g['id'],g['attributes'].get('referenceName'))
        for gv in getall(f"/v1/subscriptionGroups/{g['id']}/versions",**{'limit':50}):
            print(' GROUPVERSION',gv['id'],gv['attributes'].get('state'))
            if gv['attributes'].get('state') not in ('APPROVED','REJECTED'):
                items.append(('subscriptionGroupVersion',gv['id'],'group'))
        for sub in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptions",**{'limit':50}):
            pid=sub['attributes']['productId']
            print(' SUB',pid,sub['attributes'].get('state'),'period=',sub['attributes'].get('subscriptionPeriod'),'usa=',sub_usa_price(sub['id']))
            for sv in getall(f"/v1/subscriptions/{sub['id']}/versions",**{'limit':50}):
                print('  SUBVERSION',sv['id'],sv['attributes'].get('state'))
                if sv['attributes'].get('state') not in ('APPROVED','REJECTED'):
                    items.append(('subscriptionVersion',sv['id'],pid))
    return items
def inspect(app,ver):
    if ver is None: print('RESULT no-editable-version'); return
    print('TARGET',ver['attributes'].get('versionString'),ver['attributes'].get('appStoreState'),ver['id'])
    st,bd=call('GET',f"/v1/appStoreVersions/{ver['id']}/build",quiet=True)
    ba=(bd.get('data') or {}).get('attributes') or {}
    print('BUILD attached',(bd.get('data') or {}).get('id'),'version=',ba.get('version'),
          ba.get('processingState'),'expired=',ba.get('expired'),'encryption=',ba.get('usesNonExemptEncryption'))
    availability_verify(app)
    st,rd=call('GET',f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail",quiet=True)
    rda=(rd.get('data') or {}).get('attributes') or {}
    print('REVIEW_DETAIL notes_len=',len(rda.get('notes') or ''),'contact=',rda.get('contactEmail'),rda.get('contactPhone'))
    for loc in getall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",**{'limit':50}):
        la=loc['attributes']; summary=[]
        for sset in getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets",**{'limit':50}):
            shots=getall(f"/v1/appScreenshotSets/{sset['id']}/appScreenshots",**{'limit':50})
            complete=sum(1 for s in shots if (s['attributes'].get('assetDeliveryState') or {}).get('state')=='COMPLETE')
            summary.append(f"{sset['attributes'].get('screenshotDisplayType')}:{complete}/{len(shots)}")
        pls=getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements",**{'limit':50})
        print('LOC',la.get('locale'),'desc_len=',len(la.get('description') or ''),'keywords=',repr(la.get('keywords')),
              'support=',la.get('supportUrl'),'promo_len=',len(la.get('promotionalText') or ''),
              'whatsnew_len=',len(la.get('whatsNew') or ''),'shots=',summary,
              'placements=',sorted(p['attributes'].get('placementType') for p in pls))
    for ai in getall(f'/v1/apps/{app}/appInfos',**{'limit':10}):
        _,cat=call('GET',f"/v1/appInfos/{ai['id']}/primaryCategory",quiet=True)
        _,cat2=call('GET',f"/v1/appInfos/{ai['id']}/secondaryCategory",quiet=True)
        print('APPINFO',ai['id'],'primary=',(cat.get('data') or {}).get('id'),'secondary=',(cat2.get('data') or {}).get('id'))
        for loc in getall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations",**{'limit':50}):
            la=loc['attributes']
            print(' APPINFO_LOC',la.get('locale'),repr(la.get('name')),repr(la.get('subtitle')),la.get('privacyPolicyUrl'))
    print('ITEMS_TO_SUBMIT',collect_items(app,ver))
    for s in getall(f'/v1/apps/{app}/reviewSubmissions',**{'filter[platform]':'IOS','limit':20}):
        print('REVIEW_SUBMISSION',s['id'],s['attributes'].get('state'),'submitted=',s['attributes'].get('submittedDate'))
def remove_china(app):
    """Remove mainland China (CHN) availability only, to unblock submission
    when China SECURITY/AIGC compliance forms are PENDING_COLLECT."""
    st,av=call('GET',f'/v1/apps/{app}/appAvailabilityV2',quiet=True)
    assert st<300 and av.get('data'),f'appAvailabilityV2 read {st}'
    avid=av['data']['id']
    tas=getall(f'/v2/appAvailabilities/{avid}/territoryAvailabilities',**{'limit':200,'include':'territory'})
    chn=[t for t in tas if (((t.get('relationships') or {}).get('territory') or {}).get('data') or {}).get('id')=='CHN']
    print('CHINA entries',[(c['id'],c.get('attributes')) for c in chn])
    if not chn:
        print('CHINA no CHN territoryAvailability entry'); return False
    entry=chn[0]
    if not (entry.get('attributes') or {}).get('available'):
        print('CHINA already unavailable'); return True
    st,d=call('PATCH',f"/v1/territoryAvailabilities/{entry['id']}",
        {'data':{'type':'territoryAvailabilities','id':entry['id'],
                 'attributes':{'available':False}}})
    print('CHINA_PATCH',st,json.dumps(d)[:1500])
    if st>=400:
        # Fallback: recreate app availability without CHN (v2, included)
        keep=[t for t in tas if t['id']!=entry['id']]
        included=[{'type':'territoryAvailabilities','id':f'${i}',
                   'attributes':{'available':bool((t.get('attributes') or {}).get('available'))},
                   'relationships':{'territory':{'data':{'type':'territories',
                       'id':(((t.get('relationships') or {}).get('territory') or {}).get('data') or {}).get('id')}}}}
                  for i,t in enumerate(keep)]
        st,d=call('POST','/v2/appAvailabilities',{'data':{'type':'appAvailabilities',
            'attributes':{'availableInNewTerritories':True},
            'relationships':{'app':{'data':{'type':'apps','id':app}},
                'territoryAvailabilities':{'data':[{'type':'territoryAvailabilities','id':x['id']} for x in included]}}},
            'included':included})
        print('CHINA_RECREATE',st,json.dumps(d)[:1500])
    availability_verify(app)
    return st<300

def submit(app,ver):
    assert ver is not None,'no editable version'
    assert ver['attributes'].get('versionString')==VERSION,ver['attributes'].get('versionString')
    st,bd=call('GET',f"/v1/appStoreVersions/{ver['id']}/build",quiet=True)
    ba=(bd.get('data') or {}).get('attributes') or {}
    print('SUBMIT_GATE build',ba.get('version'),ba.get('processingState'),'expired',ba.get('expired'),'encryption',ba.get('usesNonExemptEncryption'))
    assert ba.get('version')==BUILD and ba.get('processingState')=='VALID' and not ba.get('expired'),'gate build'
    if ba.get('usesNonExemptEncryption') is not False:
        bid=bd['data']['id']
        st,d=call('PATCH',f'/v1/builds/{bid}',{'data':{'type':'builds','id':bid,'attributes':{'usesNonExemptEncryption':False}}})
        print('ENCRYPTION set false ->',st)
    st,rd=call('GET',f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail",quiet=True)
    assert len(((rd.get('data') or {}).get('attributes') or {}).get('notes') or '')>=300,'gate notes'
    if ver['attributes'].get('releaseType')!='AFTER_APPROVAL':
        st,_=call('PATCH',f"/v1/appStoreVersions/{ver['id']}",
            {'data':{'type':'appStoreVersions','id':ver['id'],'attributes':{'releaseType':'AFTER_APPROVAL'}}})
        assert st<300
    items=collect_items(app,ver); print('ITEMS_TO_SUBMIT',items)
    subs=getall(f'/v1/apps/{app}/reviewSubmissions',**{'filter[platform]':'IOS','limit':20})
    for s in subs:
        print('REVIEW_SUBMISSION existing',s['id'],s['attributes'].get('state'))
        if s['attributes'].get('state') in ('WAITING_FOR_REVIEW','IN_REVIEW'):
            print('RESULT already in review',s['id']); return
    drafts=[s for s in subs if s['attributes'].get('state')=='READY_FOR_REVIEW']
    if drafts:
        sub_id=drafts[0]['id']; print('REUSE_DRAFT',sub_id)
        st,d=call('GET',f'/v1/reviewSubmissions/{sub_id}/items',quiet=True,**{'limit':50,'include':'appAssetLibraryImage'})
        creative={i['id'] for i in d.get('included') or [] if i['type']=='appAssetLibraryImages'}
        for it in d.get('data') or []:
            rel=((it.get('relationships') or {}).get('appAssetLibraryImage',{}).get('data') or {})
            if rel.get('id') in creative:
                st2,_=call('DELETE',f"/v1/reviewSubmissionItems/{it['id']}")
                print('REVITEM_CREATIVE_REMOVED',it['id'],st2)
    else:
        st,d=call('POST','/v1/reviewSubmissions',{'data':{'type':'reviewSubmissions',
            'attributes':{'platform':'IOS'},'relationships':{'app':{'data':{'type':'apps','id':app}}}}})
        assert st<300,d; sub_id=d['data']['id']; print('CREATED_SUBMISSION',sub_id)
    def add_item(kind,rid,label):
        st,d=call('POST','/v1/reviewSubmissionItems',{'data':{'type':'reviewSubmissionItems',
            'relationships':{'reviewSubmission':{'data':{'type':'reviewSubmissions','id':sub_id}},
                             kind:{'data':{'type':kind+'s','id':rid}}}}})
        print('ADD_ITEM',kind,label,rid,'->',st)
        return st,d
    version_status=None
    for kind,rid,label in items:
        st,d=add_item(kind,rid,label)
        if kind=='appStoreVersion': version_status=st
    if version_status is not None and version_status>=400:
        print('VERSION_ADD_BLOCKED',version_status,'- trying mainland China removal')
        if remove_china(app):
            time.sleep(10)
            st,d=add_item('appStoreVersion',ver['id'],ver['attributes'].get('versionString'))
            print('VERSION_ADD_AFTER_CHINA_REMOVAL',st)
        else:
            print('CHINA_REMOVAL_FAILED')
    st,d=call('PATCH',f'/v1/reviewSubmissions/{sub_id}',
        {'data':{'type':'reviewSubmissions','id':sub_id,'attributes':{'submitted':True}}})
    print('SUBMIT_PATCH',st,json.dumps(d)[:3000]); time.sleep(15)
    st,d=call('GET',f'/v1/reviewSubmissions/{sub_id}',quiet=True)
    print('READBACK_SUBMISSION',sub_id,(d.get('data') or {}).get('attributes'))
    st,d=call('GET',f"/v1/appStoreVersions/{ver['id']}",quiet=True)
    a=(d.get('data') or {}).get('attributes') or {}
    print('READBACK_VERSION',a.get('versionString'),a.get('appStoreState'),a.get('releaseType'))
    st,d=call('GET',f'/v1/reviewSubmissions/{sub_id}/items',quiet=True,**{'limit':50})
    for it in d.get('data') or []: print(' READBACK_ITEM',it['id'],it['attributes'].get('state'))
    if a.get('appStoreState') not in ('WAITING_FOR_REVIEW','IN_REVIEW'):
        FAIL.append(f"submit state {a.get('appStoreState')}")
def play_session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    raw=os.environ.get('GOOGLE_PLAY_SERVICE_ACCOUNT_JSON') or os.environ.get('FIREBASE_SA_JSON') or ''
    assert raw,'no Play SA secret'
    creds=service_account.Credentials.from_service_account_info(json.loads(raw),
        scopes=['https://www.googleapis.com/auth/androidpublisher'])
    creds.refresh(GReq()); ps=requests.Session(); ps.headers['Authorization']=f'Bearer {creds.token}'
    return ps
def play_probe(ps):
    B=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{BUNDLE}'
    r=ps.post(f'{B}/edits',json={}); print('PLAY_PROBE edits insert ->',r.status_code,r.text[:800])
    if r.status_code>=400: return None
    eid=r.json()['id']; ps.delete(f'{B}/edits/{eid}'); return eid
def money(usd): return {'currencyCode':'USD','units':usd.split('.')[0],'nanos':int(usd.split('.')[1])*10000000}
def play_convert(ps,B,usd):
    r=ps.post(f'{B}/pricing:convertRegionPrices',json={'price':money(usd)})
    print('PLAY_CONVERT',usd,r.status_code)
    if r.status_code>=400: return {},{}
    d=r.json(); return d.get('convertedRegionPrices',{}),d.get('convertedOtherRegionsPrice',{})
def play_products(ps,B):
    base={'pro_weekly':('weekly','P1W'),'pro_monthly':('monthly','P1M'),
          'pro_yearly':('yearly','P1Y'),'pro_yearly_discount':('yearly-discount','P1Y')}
    for pid,(bp,period) in base.items():
        usd=PRODUCTS[pid][2]
        r=ps.get(f'{B}/subscriptions/{pid}'); print('PLAY_SUB get',pid,r.status_code)
        if r.status_code==404:
            conv,other=play_convert(ps,B,usd)
            regional=[{'regionCode':rc,'newSubscriberAvailability':True,
                       'price':(v.get('price') if isinstance(v,dict) and 'price' in v else v)}
                      for rc,v in conv.items()]
            if not any(x['regionCode']=='US' for x in regional):
                regional.append({'regionCode':'US','newSubscriberAvailability':True,'price':money(usd)})
            for x in regional:
                if x['regionCode']=='US': x['price']=money(usd)
            body={'packageName':BUNDLE,'productId':pid,
             'listings':[{'languageCode':'en-US','title':PRODUCTS[pid][3],'description':DESC['en-US']},
                         {'languageCode':'ar','title':PRODUCTS[pid][4],'description':DESC['ar-SA']}],
             'basePlans':[{'basePlanId':bp,
                'autoRenewingBasePlanType':{'billingPeriodDuration':period,
                    'gracePeriodDuration':'P3D','resubscribeState':'RESUBSCRIBE_STATE_ACTIVE'},
                'regionalConfigs':regional,
                'otherRegionsConfig':{'usdPrice':(other or {}).get('usdPrice',money(usd)),
                    'eurPrice':(other or {}).get('eurPrice',{'currencyCode':'EUR','units':str(int(float(usd)*0.92)),'nanos':0}),
                    'newSubscriberAvailability':True}}]}
            r=ps.post(f'{B}/subscriptions',params={'productId':pid,'regionsVersion.version':'2026/01'},json=body)
            print('PLAY_SUB create',pid,r.status_code,r.text[:1200])
            if r.status_code<400:
                r2=ps.post(f'{B}/subscriptions/{pid}/basePlans/{bp}:activate',json={})
                print('PLAY_SUB activate',pid,bp,r2.status_code,r2.text[:400])
        if r.status_code>=400: FAIL.append(f'play sub {pid}')
        if pid=='pro_yearly':
            r=ps.get(f'{B}/subscriptions/{pid}/basePlans/{bp}/offers')
            offers=[o.get('offerId') for o in ((r.json().get('subscriptionOffers',[]) if r.text.strip() else []) if r.status_code<400 else [])]
            print('PLAY_OFFERS',pid,r.status_code,offers)
            if 'free-trial-7d' not in offers:
                conv,other=play_convert(ps,B,usd)
                regions=[rc for rc in conv]
                if 'US' not in regions: regions.append('US')
                for attempt in range(12):
                    obody={'packageName':BUNDLE,'productId':pid,'basePlanId':bp,
                     'offerId':'free-trial-7d','state':'DRAFT',
                     'targeting':{'acquisitionRule':{'scope':{'thisSubscription':{}}}},
                     'regionalConfigs':[{'regionCode':rc,'newSubscriberAvailability':True} for rc in regions],
                     'otherRegionsConfig':{'otherRegionsNewSubscriberAvailability':True},
                     'phases':[{'recurrenceCount':1,'duration':'P1W',
                                'regionalConfigs':[{'regionCode':rc,'free':{}} for rc in regions],
                                'otherRegionsConfig':{'free':{}}}]}
                    r=ps.post(f'{B}/subscriptions/{pid}/basePlans/{bp}/offers',
                              params={'offerId':'free-trial-7d','regionsVersion.version':'2026/01'},json=obody)
                    print('PLAY_OFFER create free-trial-7d attempt',attempt,r.status_code,r.text[:800])
                    if r.status_code<400: break
                    import re as _re
                    m=_re.search(r'Region code ([A-Z]{2}) is not billable',r.text)
                    if not m or m.group(1) not in regions: break
                    regions.remove(m.group(1)); print('PLAY_OFFER excluded region',m.group(1))
                if r.status_code<400:
                    r2=ps.post(f'{B}/subscriptions/{pid}/basePlans/{bp}/offers/free-trial-7d:activate',json={})
                    print('PLAY_OFFER activate',r2.status_code,r2.text[:400])
                else: FAIL.append('play yearly trial offer')
    for pid in ('pro_lifetime','pro_lifetime_discount'):
        usd=PRODUCTS[pid][2]
        r=ps.get(f'{B}/oneTimeProducts/{pid}'); print('PLAY_OTP get',pid,r.status_code)
        if r.status_code==404:
            conv,other=play_convert(ps,B,usd)
            regional=[{'regionCode':rc,'availability':'AVAILABLE',
                       'price':(v.get('price') if isinstance(v,dict) and 'price' in v else v)}
                      for rc,v in conv.items()]
            if not any(x['regionCode']=='US' for x in regional):
                regional.append({'regionCode':'US','availability':'AVAILABLE','price':money(usd)})
            for x in regional:
                if x['regionCode']=='US': x['price']=money(usd)
            body={'packageName':BUNDLE,'productId':pid,
             'listings':[{'languageCode':'en-US','title':PRODUCTS[pid][3],'description':DESC['en-US']},
                         {'languageCode':'ar','title':PRODUCTS[pid][4],'description':DESC['ar-SA']}],
             'purchaseOptions':[{'purchaseOptionId':'buy',
                'buyOption':{'legacyCompatible':True},
                'regionalPricingAndAvailabilityConfigs':regional,
                'newRegionsConfig':{'usdPrice':(other or {}).get('usdPrice',money(usd)),
                    'eurPrice':(other or {}).get('eurPrice',{'currencyCode':'EUR','units':str(int(float(usd)*0.92)),'nanos':0}),
                    'availability':'AVAILABLE'}}]}
            r=ps.post(f'{B}/oneTimeProducts:batchUpdate',json={'requests':[{
                'oneTimeProduct':body,'updateMask':'listings,purchaseOptions',
                'regionsVersion':{'version':'2026/01'},'allowMissing':True,
                'latencyTolerance':'PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT'}]})
            print('PLAY_OTP create',pid,r.status_code,r.text[:1200])
            if r.status_code<400:
                r2=ps.post(f'{B}/oneTimeProducts/{pid}/purchaseOptions:batchUpdateStates',
                    json={'requests':[{'activatePurchaseOptionRequest':{
                        'packageName':BUNDLE,'productId':pid,'purchaseOptionId':'buy'}}]})
                print('PLAY_OTP activate',pid,r2.status_code,r2.text[:400])
        if r.status_code>=400: FAIL.append(f'play otp {pid}')
def _usprice(cfgs):
    for c in cfgs or []:
        if c.get('regionCode')=='US':
            pr=c.get('price') or {}
            return f"{pr.get('currencyCode')} {pr.get('units')}.{int(pr.get('nanos',0))//10000000:02d}"
    return None
def play_readback(ps,B):
    r=ps.post(f'{B}/edits',json={})
    if r.status_code>=400: print('PLAY_READBACK no edit',r.status_code,r.text[:500]); return
    eid=r.json()['id']
    try:
        r=ps.get(f'{B}/edits/{eid}/tracks')
        for tr in r.json().get('tracks',[]): print('PLAY_TRACK_RB',json.dumps(tr,ensure_ascii=False)[:1200])
        r=ps.get(f'{B}/edits/{eid}/listings')
        for li in r.json().get('listings',[]):
            loc=li.get('language')
            print('PLAY_LISTING_RB',loc,li.get('title'),'short_len',len(li.get('shortDescription') or ''),
                  'full_len',len(li.get('fullDescription') or ''))
            for typ in ('icon','featureGraphic','phoneScreenshots'):
                rr=ps.get(f'{B}/edits/{eid}/listings/{loc}/{typ}')
                imgs=(rr.json().get('images') or []) if rr.status_code<400 else []
                print('PLAY_IMAGES_RB',loc,typ,rr.status_code,len(imgs))
        r=ps.get(f'{B}/edits/{eid}/details'); print('PLAY_DETAILS_RB',r.status_code,r.text[:600])
        r=ps.get(f'{B}/edits/{eid}/bundles')
        print('PLAY_BUNDLES_RB',r.status_code,[(b.get('versionCode')) for b in (r.json().get('bundles') or [])] if r.status_code<400 else r.text[:300])
    finally: ps.delete(f'{B}/edits/{eid}')
    r=ps.get(f'{B}/subscriptions',params={'pageSize':50})
    for s_ in r.json().get('subscriptions',[]):
        for bp in s_.get('basePlans',[]):
            print('PLAY_SUB_RB',s_.get('productId'),bp.get('basePlanId'),bp.get('state'),
                  'US',_usprice(bp.get('regionalConfigs')),'regions',len(bp.get('regionalConfigs') or []),
                  'listings',[l.get('languageCode') for l in s_.get('listings',[])])
        if s_.get('productId')=='pro_yearly':
            for bp in s_.get('basePlans',[]):
                rr=ps.get(f"{B}/subscriptions/pro_yearly/basePlans/{bp['basePlanId']}/offers")
                print('PLAY_OFFERS_RB',rr.status_code,
                      [(o.get('offerId'),o.get('state'),o.get('phases')) for o in ((rr.json().get('subscriptionOffers',[]) if rr.text.strip() else []) if rr.status_code<400 else [])])
    r=ps.get(f'{B}/oneTimeProducts',params={'pageSize':50})
    for p_ in r.json().get('oneTimeProducts',[]):
        for o in p_.get('purchaseOptions',[]):
            print('PLAY_OTP_RB',p_.get('productId'),o.get('purchaseOptionId'),o.get('state'),
                  'US',_usprice(o.get('regionalPricingAndAvailabilityConfigs')),
                  'regions',len(o.get('regionalPricingAndAvailabilityConfigs') or []),
                  'listings',[l.get('languageCode') for l in p_.get('listings',[])])
def play_mode():
    meta=load_meta(); ps=play_session()
    B=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{BUNDLE}'
    UB=f'https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{BUNDLE}'
    if play_probe(ps) is None:
        print('RESULT play-record-absent: API cannot create Play record. Manual: create app '
              '"AI Resume Builder: ATS CV" package com.roidnet.airesumebuilder.atscv, rerun mode=play.')
        sys.exit(2)
    r=ps.post(f'{B}/edits',json={}); assert r.status_code<400,r.text[:500]
    eid=r.json()['id']; print('PLAY_EDIT',eid); committed=False
    try:
        aab=os.environ.get('AAB_PATH','')
        _rb=ps.get(f'{B}/edits/{eid}/bundles')
        _codes=[b.get('versionCode') for b in (_rb.json().get('bundles') or [])] if _rb.status_code<400 else []
        print('PLAY_BUNDLES_EXISTING',_codes)
        if BUILD in _codes or str(BUILD) in [str(c) for c in _codes]:
            print('PLAY_AAB already uploaded code',BUILD,'skip upload')
        elif aab and os.path.exists(aab):
            r=ps.post(f'{UB}/edits/{eid}/bundles',params={'uploadType':'media'},
                data=open(aab,'rb').read(),headers={'Content-Type':'application/octet-stream'},timeout=900)
            print('PLAY_AAB_UPLOAD',r.status_code,r.text[:600]); assert r.status_code<400
        else: raise SystemExit('PLAY_AAB missing: AAB_PATH not set/found, refusing track put')
        for loc,t in meta['play']['locales'].items():
            r=ps.put(f'{B}/edits/{eid}/listings/{loc}',json={'language':loc,'title':t['title'],
                'shortDescription':t['shortDescription'],'fullDescription':t['fullDescription']})
            print('PLAY_LISTING',loc,r.status_code,r.text[:300])
            dirloc='en' if loc=='en-US' else 'ar'
            plan=[('icon',[os.path.join(SRC,'store/images/play-icon-512.png')]),
                  ('featureGraphic',[os.path.join(SRC,f'store/images/play-feature-graphic-{dirloc}.png')]),
                  ('phoneScreenshots',sorted(glob.glob(os.path.join(SRC,f'store/images/play-phone/{dirloc}/*.png'))))]
            for typ,files in plan:
                r=ps.delete(f'{B}/edits/{eid}/listings/{loc}/{typ}')
                print('PLAY_IMG_DELETE',loc,typ,r.status_code)
                for f in files:
                    r=ps.post(f'{UB}/edits/{eid}/listings/{loc}/{typ}',params={'uploadType':'media'},
                        data=open(f,'rb').read(),headers={'Content-Type':'image/png'})
                    print('PLAY_IMG',loc,typ,os.path.basename(f),r.status_code)
                    assert r.status_code<400,r.text[:500]
        r=ps.get(f'{B}/edits/{eid}/details'); det=r.json() if r.status_code<400 else {}
        det.update({'contactEmail':EMAIL,'contactWebsite':SUPPORT,'contactPhone':PHONE,'defaultLanguage':'en-US'})
        r=ps.put(f'{B}/edits/{eid}/details',json=det); print('PLAY_DETAILS',r.status_code,r.text[:500])
        notes=[{'language':loc,'text':t['whatsNew']} for loc,t in meta['play']['locales'].items()]
        r=ps.put(f'{B}/edits/{eid}/tracks/production',json={'track':'production','releases':[{
            'name':VERSION,'versionCodes':[BUILD],'status':'draft','releaseNotes':notes}]})
        print('PLAY_TRACK_PUT',r.status_code,r.text[:1000]); assert r.status_code<400
        r=ps.post(f'{B}/edits/{eid}:validate',json={}); print('PLAY_VALIDATE',r.status_code,r.text[:2000])
        r=ps.post(f'{B}/edits/{eid}:commit',params={'changesNotSentForReview':'false'},json={})
        print('PLAY_COMMIT_SEND',r.status_code,r.text[:2000]); committed=r.status_code<400
        if not committed: FAIL.append('play commit')
    finally:
        if not committed:
            r=ps.delete(f'{B}/edits/{eid}'); print('PLAY_EDIT_DELETE_UNCOMMITTED',r.status_code)
    import csv as _csv,io as _io
    csv_data=open(os.path.join(SRC,'store/data_safety.csv'),'rb').read()
    _rows=list(_csv.DictReader(_io.StringIO(csv_data.decode('utf-8'))))
    _sel={r['Response ID (machine readable)'] for r in _rows if r['Response value'].strip().lower()=='true' and r['Response ID (machine readable)'].startswith('PSL_') and 'PSL_DATA_TYPES' not in r['Question ID (machine readable)']}
    _types=[r['Response ID (machine readable)'] for r in _rows if 'PSL_DATA_TYPES' in r['Question ID (machine readable)'] and r['Response value'].strip().lower()=='true']
    _blank=[t for t in _types if not any(r['Question ID (machine readable)']==f'PSL_DATA_USAGE_RESPONSES:{t}:PSL_DATA_USAGE_EPHEMERAL' and r['Response value'].strip() for r in _rows)]
    print('DATA_SAFETY selected_types',_types,'blank_ephemeral',len(_blank),_blank)
    assert not _blank,'blank ephemeral for selected type'
    r=ps.post(f'{B}/dataSafety',json={'safetyLabels':csv_data.decode('utf-8')})
    print('PLAY_DATA_SAFETY_POST',r.status_code,r.text[:800])
    if r.status_code!=204: FAIL.append(f'data safety {r.status_code}')
    play_products(ps,B); play_readback(ps,B)
def products_mode(app):
    print('=== APPLE ==='); seen={}
    for g in getall(f'/v1/apps/{app}/subscriptionGroups',**{'limit':50}):
        for sub in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptions",**{'limit':50}):
            seen[sub['attributes']['productId']]=(sub['attributes'].get('state'),sub_usa_price(sub['id']))
    for iap in getall(f'/v1/apps/{app}/inAppPurchasesV2',**{'limit':50}):
        seen[iap['attributes']['productId']]=(iap['attributes'].get('state'),iap_usa_price(iap['id']))
    for pid,(kind,period,usd,en,ar) in PRODUCTS.items():
        print('APPLE_PRODUCT',apple_pid(pid),'plan',usd,'live',seen.get(apple_pid(pid)))
    print('=== PLAY ===')
    ps=play_session(); B=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{BUNDLE}'
    if play_probe(ps) is None: print('PLAY_PRODUCT pending-record (record absent)')
    else: play_readback(ps,B)
    print('=== REVENUECAT ===')
    key=os.environ.get('REVENUECAT_DEV_KEY','').strip()
    if not key: print('RC no key'); return
    H={'Authorization':'Bearer '+key}
    def items(path):
        out,url=[],path
        while url:
            r=requests.get('https://api.revenuecat.com'+url,headers=H,timeout=90)
            if r.status_code>=400: print('RC_ERR',url,r.status_code,r.text[:300]); break
            d=r.json(); out+=d.get('items',[]); url=d.get('next_page')
        return out
    proj='proj3aeecff2'; prods=items(f'/v2/projects/{proj}/products?limit=100')
    for p in sorted(prods,key=lambda x:x.get('store_identifier') or ''):
        print('RC_PRODUCT',p.get('store_identifier'),p.get('type'),'app',p.get('app_id'))
    byid={p['id']:p.get('store_identifier') for p in prods}
    for e in items(f'/v2/projects/{proj}/entitlements?limit=100'):
        eps=items(f"/v2/projects/{proj}/entitlements/{e['id']}/products?limit=100")
        print('RC_ENTITLEMENT',e.get('lookup_key'),sorted(x.get('store_identifier') for x in eps))
    for o in items(f'/v2/projects/{proj}/offerings?limit=100'):
        for x in items(f"/v2/projects/{proj}/offerings/{o['id']}/packages?limit=100"):
            att=items(f"/v2/projects/{proj}/packages/{x['id']}/products?limit=100")
            print('RC_OFFERING',o.get('lookup_key'),'current',o.get('is_current'),x.get('lookup_key'),
                  sorted(byid.get((pp.get('product') or {}).get('id')) or (pp.get('product') or {}).get('store_identifier') for pp in att))
def main():
    print('MODE',MODE)
    if MODE=='play':
        play_mode(); print('FAILURES',FAIL); return 1 if FAIL else 0
    app=guard_app(); ver=editable_version(app)
    if MODE=='inspect': inspect(app,ver)
    elif MODE=='prepare':
        assert ver is not None,'no editable version'; meta=load_meta()
        prepare_version(app,ver); prepare_app_info(app,meta)
        vlocs=prepare_version_locs(ver,meta); prepare_review_detail(ver)
        prepare_screenshots(vlocs); prepare_creative(app,vlocs)
        prepare_products(app); app_price_free(app); availability_verify(app)
        print('--- read-back ---'); inspect(app,editable_version(app))
    elif MODE=='submit': submit(app,ver)
    elif MODE=='products': products_mode(app)
    else: raise SystemExit(f'unknown MODE {MODE}')
    print('FAILURES',FAIL); return 1 if FAIL else 0
if __name__=='__main__': sys.exit(main())
