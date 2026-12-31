"""Guarded Play listing fixes for omar2-audit #58 invoice (privacy/terms
links), #59 ielts (Arabic 21->42 of 120 + support line), #60 satprep
(strip <b> tags), #61 pmpprep (Spanish spelling), #65 toddlerspeech
(support line), #67 awscloudpractitioner (Arabic exam-format numbers).
Audit prints live state/full text for target locales. Apply changes only
missing/wrong items, explicit send, independent read-back. Exact packages,
contact-email guard. Prices/products untouched."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
mode = sys.argv[1]; assert mode in ("audit", "apply")
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token, "Content-Type": "application/json"}
def call(method, url, body=None):
    r = urllib.request.Request(url, method=method, headers=H,
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            raw = resp.read().decode(); return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8", "replace")[:1000]}
def api(pkg): return "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(pkg)
def listings(pkg):
    st, edit = call("POST", api(pkg) + "/edits", {}); assert st == 200, edit
    eid = edit["id"]
    st, det = call("GET", f"{api(pkg)}/edits/{eid}/details"); assert st == 200, det
    st, lst = call("GET", f"{api(pkg)}/edits/{eid}/listings"); assert st == 200, lst
    return eid, det, lst.get("listings") or []
PRIV = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"
LABELS = {
 "ar": ("سياسة الخصوصية: ", "الشروط والأحكام: ", "للدعم والاستفسار: "),
 "tr": ("Gizlilik Politikası: ", "Kullanım Şartları: ", "Destek: "),
 "es": ("Política de privacidad: ", "Términos de uso: ", "Soporte: "),
 "de": ("Datenschutzerklärung: ", "Nutzungsbedingungen: ", "Support: "),
 "fr": ("Politique de confidentialité : ", "Conditions d'utilisation : ", "Assistance : "),
 "pt": ("Política de privacidade: ", "Termos de uso: ", "Suporte: "),
}
def labels(lang):
    return LABELS.get(lang[:2], ("Privacy Policy: ", "Terms of Use: ", "Support: "))
def add_missing(lang, full, links=True, support=True):
    pl, tl, sl = labels(lang); add = []
    if support and "info@roidnet.com" not in full:
        add.append(sl + "info@roidnet.com")
    if links and PRIV not in full: add.append(pl + PRIV)
    if links and TERMS not in full: add.append(tl + TERMS)
    if add: full = full.rstrip() + "\n\n" + "\n".join(add)
    return full, add
def fix_invoice(lang, full):
    return add_missing(lang, full)
def fix_ielts(lang, full):
    if lang.startswith("ar"):
        full = full.replace("(21 من 120", "(42 من 120").replace("21 من 120 سؤالًا", "42 من 120 سؤالًا")
    return add_missing(lang, full, links=False)
def fix_sat(lang, full):
    new = full.replace("<b>", "").replace("</b>", "")
    if lang.startswith("es"):
        new = new.replace(
            "202 preguntas originales estilo SAT en álgebra (61), análisis de datos (55) y geometría (61), cada una con solución paso a paso.",
            "365 preguntas originales estilo SAT de álgebra, análisis de datos y geometría, cada una con solución paso a paso.\n\n"
            "Lectura y escritura\n"
            "200 preguntas originales estilo SAT de lectura y escritura, cada una con explicación clara.")
        new = new.replace("60 palabras frecuentes del SAT", "120 palabras frecuentes del SAT")
    return new, (["strip_b_es_numbers"] if new != full else [])
def fix_pmp(lang, full):
    new = full
    if lang.startswith("ar"):
        for old, rep in [("الأشخاص: 404", "الأشخاص: 559"), ("العمليات: 477", "العمليات: 681"),
                         ("بيئة الأعمال: 266", "بيئة الأعمال: 386"), ("أجايل والهجين: 344", "أجايل والهجين: 374")]:
            new = new.replace(old, rep)
    if lang.startswith("es"):
        for old, rep in [("gestiónas", "gestionas"), ("Linea Gantt", "Línea Gantt"),
                         ("preparacion", "preparación"), ("prediccion", "predicción"),
                         ("opcion", "opción"), ("Respuestás", "Respuestas"),
                         ("por que", "por qué")]:
            new = new.replace(old, rep)
    return new, (["es_spelling"] if new != full else [])
def fix_toddler(lang, full):
    return add_missing(lang, full, links=False)
AWS_AR = ("شكل الاختبار: 65 سؤالًا في 90 دقيقة، وعلامة النجاح 700. "
          "نسب المجالات: 24% و30% و34% و12%. "
          "المجاني: حتى 100 سؤال في كل مجال.")
def fix_aws(lang, full):
    if not lang.startswith("ar") or "65 سؤالًا" in full:
        return full, []
    marker = "سياسة الخصوصية"
    if marker in full:
        head, sep, tail = full.partition(marker)
        return head.rstrip() + "\n\n" + AWS_AR + "\n\n" + sep + tail, ["aws_ar_numbers"]
    return full.rstrip() + "\n\n" + AWS_AR, ["aws_ar_numbers"]
JOBS = [("com.roidnet.invoice", fix_invoice),
        ("com.roidnet.ielts", fix_ielts),
        ("com.roidnet.satprep", fix_sat),
        ("com.roidnet.pmpprep", fix_pmp),
        ("com.roidnet.toddlerspeech", fix_toddler),
        ("com.roidnet.awscloudpractitioner", fix_aws)]
FULL_PRINT = {("com.roidnet.satprep", "es"), ("com.roidnet.pmpprep", "ar"),
              ("com.roidnet.ielts", "ar"), ("com.roidnet.awscloudpractitioner", "ar")}
for pkg, fixer in JOBS:
    eid, det, items = listings(pkg); changed = []
    print("PKG", pkg, "email", det.get("contactEmail"), "locales", [x.get("language") for x in items], flush=True)
    assert det.get("contactEmail") == "info@roidnet.com", (pkg, det.get("contactEmail"))
    for it in items:
        full = it.get("fullDescription") or ""
        new, added = fixer(it["language"], full)
        print("LOCALE", pkg, it["language"], "len", len(full), "->", len(new), "added", added,
              "priv", PRIV in full, "terms", TERMS in full, "support", "info@roidnet.com" in full, flush=True)
        if mode == "audit" and (pkg, it["language"][:2]) in FULL_PRINT:
            print("FULLTEXT_BEGIN", pkg, it["language"], flush=True)
            print(full, flush=True)
            print("FULLTEXT_END", pkg, it["language"], flush=True)
        if mode == "apply":
            assert len(new) <= 4000, (pkg, it["language"], len(new))
        if mode == "apply" and new != full:
            body = {"language": it["language"], "title": it.get("title"),
                    "shortDescription": it.get("shortDescription"), "fullDescription": new}
            st, d = call("PUT", f"{api(pkg)}/edits/{eid}/listings/{it['language']}", body)
            print("PUT", pkg, it["language"], st, flush=True); assert st == 200, d
            changed.append(it["language"])
    if mode == "audit":
        st, _ = call("DELETE", f"{api(pkg)}/edits/{eid}"); print("AUDIT_EDIT_DELETED", pkg, st, flush=True); continue
    print("CHANGED", pkg, changed, flush=True)
    if not changed:
        st, _ = call("DELETE", f"{api(pkg)}/edits/{eid}"); print("NOCHANGE_DELETED", pkg, st, flush=True); continue
    st, d = call("POST", f"{api(pkg)}/edits/{eid}:validate", {})
    print("VALIDATE", pkg, st, flush=True); assert st == 200, d
    st, d = call("POST", f"{api(pkg)}/edits/{eid}:commit?changesNotSentForReview=false", {})
    print("COMMIT_SEND", pkg, st, flush=True); assert st == 200, d
    eid2, det2, items2 = listings(pkg)
    for it in items2:
        full = it.get("fullDescription") or ""
        print("READBACK", pkg, it["language"], "len", len(full),
              "priv", PRIV in full, "terms", TERMS in full,
              "support", "info@roidnet.com" in full, "b_tag", "<b>" in full, flush=True)
        if pkg.endswith(".invoice"):
            assert PRIV in full and TERMS in full, it["language"]
        if pkg.endswith(".ielts"):
            assert "info@roidnet.com" in full, it["language"]
            if it["language"].startswith("ar"):
                assert "42 من 120" in full and "21 من 120" not in full
        if pkg.endswith(".satprep"):
            assert "<b>" not in full and "</b>" not in full, it["language"]
            if it["language"].startswith("es"):
                assert "365 preguntas" in full and "200 preguntas" in full and "120 palabras" in full
        if pkg.endswith(".pmpprep") and it["language"].startswith("ar"):
            assert all(x in full for x in ("559", "681", "386", "374"))
        if pkg.endswith(".toddlerspeech"):
            assert "info@roidnet.com" in full, it["language"]
        if pkg.endswith(".awscloudpractitioner") and it["language"].startswith("ar"):
            assert "65 سؤالًا" in full and "700" in full
    st, _ = call("DELETE", f"{api(pkg)}/edits/{eid2}"); print("READBACK_EDIT_DELETED", pkg, st, flush=True)
print("DONE_OK", flush=True)
