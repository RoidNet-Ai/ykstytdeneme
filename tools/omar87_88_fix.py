#!/usr/bin/env python3
"""omar2-audit #87/#88 fix: remove false/unverified listing claims, unify, fix Fusha/Turkish spelling. Exact packages, explicit send, read-back."""
import sys, time, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok=R.play_token(); assert ptok

def repl(text, pairs):
    for old,new in pairs:
        assert old in text, f"missing: {old[:60]}"
        text=text.replace(old,new)
    return text

def fix87(lang, full):
    if lang=="ar":
        full=repl(full,[
         ("يعتمد التطبيق على تقنيات AI ترجمة الذكاء الاصطناعي للحصول على أفضل نتائج ترجمة","يعتمد التطبيق على الذكاء الاصطناعي للحصول على ترجمة دقيقة"),
         ("✅ مترجم مجاني وسريع: بدون تعقيد أو اشتراكات معقدة","✅ مترجم مجاني وسريع ودون تعقيد"),
         ("✅ برنامج ترجمه انجليزي عربي موثوق: يساعدك في الدراسة، العمل، والسفر","✅ مترجم موثوق يساعدك في الدراسة والعمل والسفر"),
         ("او احفظ الترجمة بالمفضلة لديك لتعود إليها لاحقاً","أو احفظ الترجمة في المفضلة لتعود إليها لاحقًا"),
        ])
        # unify spelling in body (keep title/short search form untouched)
        full=full.replace("انجليزي","إنجليزي").replace("بالإنجليزي","بالإنجليزية").replace("من الإنجليزي إلى العربي","من الإنجليزية إلى العربية").replace("إنجليزي → عربي أو عربي → إنجليزي","إنجليزية ← عربية أو عربية ← إنجليزية")
        assert "اشتراكات" not in full and "ترجمه" not in full
    else:
        full=repl(full,[
         ("✅ Language detection – automatically detects the input language\n",""),
         ("✅ Free text translation – no limits for translating text instantly","✅ Free text translation – translate text instantly"),
         ("✅ Smart dictionary – understand words and meanings with Arabic English dictionary features\n",""),
         ("3️⃣ Copy, share, or use the translation anywhere","3️⃣ Copy, share, or save the translation to favorites for later"),
         ("✅ AI assistant for languages – improve your communication with language translate ai\n",""),
        ])
        assert "no limits" not in full and "Language detection" not in full and "Smart dictionary" not in full
    return full

def fix88(lang, full):
    if lang=="ar":
        full=repl(full,[
         ("يفهم المعنى، مو بس كلمات","يفهم المعنى لا الكلمات وحدها"),
         ("مترجم جميع اللغات مع إمكانية التوسع مستقبلاً","ترجمة بين العربية والتركية في الاتجاهين"),
         ("ومترجم كتابه يومي","ومترجم كتابة يومي"),
         ("تصميم مستوحى من تطبيقات مثل ترجمة جوجل لكن أكثر بساطة","واجهة بسيطة وسريعة دون تعقيد"),
         ("تجربة ترجمة ذكاء اصطناعي مجانية دائماً","تجربة ترجمة بالذكاء الاصطناعي مجانية"),
         ("لتعود إليها لاحقاً","لتعود إليها لاحقًا"),
        ])
        full=full.replace("لاحقاً","لاحقًا")
        assert "جميع اللغات" not in full and "مو بس" not in full and "جوجل" not in full and "كتابه" not in full
    else:
        full=repl(full,[
         ("en güçlü ve hızlı","hızlı"),
         ("✅ güvenilir arapça çeviri programı hem çevrimiçi hem çevrimdışı","✅ güvenilir Arapça çeviri programı"),
         ("✅ tüm çeviri programları ve çeviri araçları tek uygulamada","✅ Arapça ve Türkçe çeviri tek uygulamada"),
        ])
        full=full.replace("cevirmen","çevirmen").replace("ceviri","çeviri")
        full=re.sub(r"\barapça\b","Arapça",full); full=re.sub(r"\btürkçe\b","Türkçe",full)
        full=full.replace("Arapça türkçe","Arapça Türkçe")
        assert "çevrimdışı" not in full and "tüm çeviri programları" not in full and "cevir" not in full and "en güçlü" not in full
    return full

for pkg,fix in (("com.roidnet.arabic.english.ai.translator",fix87),("com.roidnet.arabic.turkish.ai.translator",fix88)):
    def open_edit():
        for a in range(6):
            st,edit=http("POST",f"{PB}/{pkg}/edits",ptok,{})
            if st==200: return edit["id"]
            time.sleep(10)
        raise AssertionError(edit)
    eid=open_edit()
    st,det=http("GET",f"{PB}/{pkg}/edits/{eid}/details",ptok)
    assert det.get("contactEmail")=="info@roidnet.com",det
    st,lst=http("GET",f"{PB}/{pkg}/edits/{eid}/listings",ptok)
    new={}
    for it in lst.get("listings") or []:
        nf=fix(it["language"], it.get("fullDescription") or "")
        assert len(nf)<=4000
        new[it["language"]]=nf
        st,d=http("PUT",f"{PB}/{pkg}/edits/{eid}/listings/{it['language']}",ptok,
                  {"language":it["language"],"title":it.get("title"),"shortDescription":it.get("shortDescription"),"fullDescription":nf})
        print(pkg,it["language"],"PUT",st,"len",len(nf),flush=True); assert st==200,d
    st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:validate",ptok,{}); print(pkg,"VALIDATE",st,flush=True); assert st==200,d
    for a in range(6):
        st,d=http("POST",f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",ptok,{})
        print(pkg,"COMMIT_SEND",st,a,flush=True)
        if st==200: break
        time.sleep(15)
    assert st==200,d
    eid2=open_edit()
    st,lst2=http("GET",f"{PB}/{pkg}/edits/{eid2}/listings",ptok)
    for it in lst2.get("listings") or []:
        assert (it.get("fullDescription") or "")==new[it["language"]],(pkg,it["language"])
        print(pkg,it["language"],"READBACK_OK len",len(new[it["language"]]),flush=True)
    http("DELETE",f"{PB}/{pkg}/edits/{eid2}",ptok)
print("FIX_OK",flush=True)
