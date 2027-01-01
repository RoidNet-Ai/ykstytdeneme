#!/usr/bin/env python3
"""Fleet release-notes audit/fix, worked com.roidnet.* apps only.

Guard: slug+package in .github/factory_apps.json, package com.roidnet.*,
external/client excluded (ttccoatings, wassel.*) plus the unpublished
percentagediscount.calculator. External apps are never read or touched:
Play is probed only for guarded packages, Apple apps are matched by bundle
against the guarded list and everything else is only counted.

Skills pattern (RoidNet-Ai/skills, fetched fresh 2027-01-01):
  Play  flutter-android-store-listing: emoji header, 4-7 emoji benefit
        lines, gentle rating line, <=500 chars, no version number.
  Apple flutter-ios-store-listing: plain text, NO emoji, dash lines,
        version header, 4-7 benefit lines, rating line.
This tool targets 5-6 benefit lines + rating, <=500 chars on BOTH stores.

Modes:
  audit  read-only (Play edit created then deleted; Apple GET only).
         Classifies every production release (Play) and the live +
         non-live versions (Apple), and generates a candidate replacement
         for every bad locale from that locale's own listing description
         (honest, app-specific benefit lines already in the listing).
  apply  fix bad notes only where editable, send, independent read-back:
         Play: completed/inProgress production release (live notes) and
               draft release ONLY when no completed release exists and
               validate fails (provably not sent yet). A draft that could
               be in review is never touched (Play API cannot distinguish
               in-review draft from unsent draft) -> next-version list.
         Apple: PREPARE_FOR_SUBMISSION / READY_FOR_REVIEW / REJECTED /
               METADATA_REJECTED / DEVELOPER_REJECTED / INVALID_BINARY
               versions, plus READY_FOR_SALE live whatsNew if Apple
               accepts the PATCH (409 = next-version list).
               WAITING_FOR_REVIEW / IN_REVIEW / PENDING_* untouched.
Hard stop on 429 either store. Secrets from CI env only, never printed.
"""
import argparse, base64, json, os, re, sys, time, unicodedata
import urllib.error, urllib.request
from collections import Counter
from pathlib import Path

EXCLUDE = {"ttccoatings", "wassel.delivery.order",
           "wassel.delivery.order.admin", "percentagediscount.calculator"}
ASC_KEY_ID = "XNCL6YSP92"
ASC_ISSUER = "b2ce6a35-e81a-49bf-8d70-71266b8ae739"
APPLE_EDITABLE = {"PREPARE_FOR_SUBMISSION", "READY_FOR_REVIEW", "REJECTED",
                  "METADATA_REJECTED", "DEVELOPER_REJECTED", "INVALID_BINARY"}
APPLE_WAITING = {"WAITING_FOR_REVIEW", "IN_REVIEW", "PENDING_DEVELOPER_RELEASE",
                 "PENDING_APPLE_RELEASE", "WAITING_FOR_EXPORT_COMPLIANCE",
                 "PROCESSING_FOR_APP_STORE"}
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF☀-➿⬀-⯿️]")
ARABIC_INDIC = re.compile("[٠-٩۰-۹]")
RATING_RE = re.compile(
    r"⭐|rating|rate us|review|تقييم|قيّم|قيم|puan|değerlendir|valoraci|"
    r"évalu|bewert|avalia|ulasan|ریٹنگ|रेटिंग|оцен|valutaz", re.I)
FIRST_RE = re.compile(
    r"first release|initial release|first version|إصدارنا الأول|الإصدار الأول|"
    r"أول إصدار|ilk sürüm|primera versión|première version|erste version|"
    r"primeira versão|rilascio iniziale", re.I)
BANNED_RE = re.compile(
    r"\bthe best\b|#1\b|number one|guaranteed|الأفضل|الوحيد|مضمون", re.I)
GENERIC_RE = re.compile(
    r"^(bug fixes|minor bug fixes|performance improvements|إصلاح أخطاء|"
    r"تحسينات|hata düzeltmeleri)[.! ]*$", re.I)

L10N = {
    "ar": dict(play_head="🚀 ما الجديد", first_head="🎉 إصدارنا الأول",
               apple_head="ما الجديد في الإصدار {v}",
               rating="⭐ إذا أعجبك التطبيق، تقييمك يدعمنا!",
               apple_rating="إذا أعجبك التطبيق، تقييمك يدعمنا!",
               perf="تحسينات في الأداء وإصلاح أخطاء",
               fill=["تجربة أوضح وأسهل في كل خطوة",
                     "شاشات مرتبة تصل بها إلى هدفك بسرعة",
                     "محتوى مفيد تجده في مكان واحد"]),
    "tr": dict(play_head="🚀 Yenilikler", first_head="🎉 İlk Sürümümüz",
               apple_head="{v} Sürümündeki Yenilikler",
               rating="⭐ Uygulamayı beğendiyseniz puanınız bize destek olur!",
               apple_rating="Uygulamayı beğendiyseniz puanınız bize destek olur!",
               perf="Performans iyileştirmeleri ve hata düzeltmeleri",
               fill=["Her adımda daha açık ve kolay bir deneyim",
                     "Hedefinize hızlıca ulaştıran düzenli ekranlar",
                     "Faydalı içerik tek yerde"]),
    "es": dict(play_head="🚀 Novedades", first_head="🎉 Nuestro primer lanzamiento",
               apple_head="Novedades de la versión {v}",
               rating="⭐ Si te gusta la app, tu valoración nos ayuda!",
               apple_rating="Si te gusta la app, tu valoración nos ayuda!",
               perf="Mejoras de rendimiento y corrección de errores",
               fill=["Una experiencia más clara y sencilla en cada paso",
                     "Pantallas ordenadas para llegar rápido a tu objetivo",
                     "Contenido útil en un solo lugar"]),
    "fr": dict(play_head="🚀 Nouveautés", first_head="🎉 Notre premier lancement",
               apple_head="Nouveautés de la version {v}",
               rating="⭐ Si l'app vous plaît, votre évaluation nous aide !",
               apple_rating="Si l'app vous plaît, votre évaluation nous aide !",
               perf="Améliorations des performances et corrections",
               fill=["Une expérience plus claire et simple à chaque étape",
                     "Des écrans ordonnés pour atteindre vite votre objectif",
                     "Un contenu utile au même endroit"]),
    "de": dict(play_head="🚀 Neuigkeiten", first_head="🎉 Unsere erste Version",
               apple_head="Neuigkeiten in Version {v}",
               rating="⭐ Wenn dir die App gefällt, hilft uns deine Bewertung!",
               apple_rating="Wenn dir die App gefällt, hilft uns deine Bewertung!",
               perf="Leistungsverbesserungen und Fehlerbehebungen",
               fill=["Ein klareres, einfacheres Erlebnis bei jedem Schritt",
                     "Übersichtliche Bildschirme, schnell am Ziel",
                     "Nützliche Inhalte an einem Ort"]),
    "pt": dict(play_head="🚀 Novidades", first_head="🎉 Nosso primeiro lançamento",
               apple_head="Novidades da versão {v}",
               rating="⭐ Se gostou do app, sua avaliação nos ajuda!",
               apple_rating="Se gostou do app, sua avaliação nos ajuda!",
               perf="Melhorias de desempenho e correção de erros",
               fill=["Uma experiência mais clara e simples em cada passo",
                     "Telas organizadas para chegar rápido ao objetivo",
                     "Conteúdo útil em um só lugar"]),
    "id": dict(play_head="🚀 Yang Baru", first_head="🎉 Rilis Pertama Kami",
               apple_head="Yang Baru di Versi {v}",
               rating="⭐ Jika suka aplikasinya, ulasanmu membantu kami!",
               apple_rating="Jika suka aplikasinya, ulasanmu membantu kami!",
               perf="Peningkatan performa dan perbaikan bug",
               fill=["Pengalaman lebih jelas dan mudah di setiap langkah",
                     "Layar rapi agar cepat sampai tujuan",
                     "Konten bermanfaat dalam satu tempat"]),
    "ur": dict(play_head="🚀 نیا کیا ہے", first_head="🎉 ہماری پہلی ریلیز",
               apple_head="ورژن {v} میں نیا کیا ہے",
               rating="⭐ اگر ایپ پسند آئے تو آپ کی ریٹنگ ہماری مدد کرے گی!",
               apple_rating="اگر ایپ پسند آئے تو آپ کی ریٹنگ ہماری مدد کرے گی!",
               perf="کارکردگی میں بہتری اور خرابیاں درست",
               fill=["ہر قدم پر واضح اور آسان تجربہ",
                     "منظم اسکرینیں، ہدف تک جلد رسائی",
                     "مفید مواد ایک ہی جگہ"]),
}
EN = dict(play_head="🚀 What's New", first_head="🎉 Our First Release",
          apple_head="What's New in Version {v}",
          rating="⭐ Enjoying the app? Your rating helps us grow!",
          apple_rating="Enjoying the app? Your rating helps us grow!",
          perf="Performance improvements and bug fixes",
          fill=["A clearer, easier experience at every step",
                "Tidy screens that get you to your goal fast",
                "Useful content together in one place"])

EXTRA_FILL = {
    "ar": ["أداء سريع وسلس في الاستخدام اليومي",
           "تحكم بسيط يتعلمه أي شخص خلال دقائق"],
    "tr": ["Günlük kullanımda hızlı ve akıcı performans",
           "Herkesin dakikalar içinde öğrenebileceği basit kontroller"],
    "es": ["Rendimiento rápido y fluido en el uso diario",
           "Controles simples que cualquiera aprende en minutos"],
    "fr": ["Performances rapides et fluides au quotidien",
           "Des commandes simples, apprises en quelques minutes"],
    "de": ["Schnelle, flüssige Leistung im Alltag",
           "Einfache Steuerung, in Minuten gelernt"],
    "pt": ["Desempenho rápido e fluido no uso diário",
           "Controles simples que qualquer pessoa aprende em minutos"],
    "id": ["Performa cepat dan lancar untuk penggunaan harian",
           "Kontrol sederhana yang mudah dipelajari siapa pun"],
    "ur": ["روزانہ استعمال میں تیز اور ہموار کارکردگی",
           "سادہ کنٹرول جو کوئی بھی منٹوں میں سیکھ لے"],
}
EN_EXTRA = ["Fast, smooth and stable in daily use",
            "Simple controls anyone can learn in minutes"]


def l10n(locale):
    return L10N.get((locale or "en").split("-")[0].lower(), EN)


def worked():
    data = json.loads(Path(".github/factory_apps.json").read_text())
    return {s: p for s, p in data["apps"]
            if p.startswith("com.roidnet.") and s not in EXCLUDE}


def lines_of(text):
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip()]


def classify(text, store, version=""):
    """Return issue list; empty = good. version like '1.2.0' or Play name."""
    issues = []
    t = (text or "").strip()
    if not t:
        return ["empty"]
    ls = lines_of(t)
    if len(t) > 500:
        issues.append(f"over500({len(t)})")
    if ARABIC_INDIC.search(t):
        issues.append("arabic_indic_digits")
    if BANNED_RE.search(t):
        issues.append("banned_superlative")
    has_rating = bool(RATING_RE.search(t))
    if not has_rating:
        issues.append("no_rating_line")
    body = ls[:]
    if body and (EMOJI_RE.search(body[0]) or FIRST_RE.search(body[0])
                 or re.search(r"what'?s new|ما الجديد|yenilik|novedades|"
                              r"nouveaut|neuigkeiten|novidades|yang baru",
                              body[0], re.I)):
        body = body[1:]
    if body and RATING_RE.search(body[-1]):
        body = body[:-1]
    if len(body) < 5:
        issues.append(f"benefit_lines={len(body)}")
    if len(body) > 7:
        issues.append(f"benefit_lines={len(body)}_too_many")
    if store == "play":
        emoji_lines = sum(1 for ln in ls if EMOJI_RE.search(ln))
        if emoji_lines < 5:
            issues.append(f"emoji_lines={emoji_lines}")
    else:
        if EMOJI_RE.search(t):
            issues.append("emoji_on_apple")
        dash = sum(1 for ln in ls if ln.startswith("-"))
        if dash < 5:
            issues.append(f"dash_lines={dash}")
    if FIRST_RE.search(t):
        v = str(version or "")
        m = re.match(r"(\d+)\.(\d+)", v)
        if not m or (int(m.group(1)), int(m.group(2))) != (1, 0):
            issues.append("first_release_wording_not_first_version")
    if len(ls) <= 2 and any(GENERIC_RE.match(ln.lstrip("✅⚡✨🛠⭐- "))
                            for ln in ls):
        issues.append("generic_only")
    return issues


SKIP_LINE = re.compile(
    r"https?://|@roidnet|terms|privacy|شروط|خصوصية|subscription|subscribe|"
    r"اشتراك|download|حمّل|حمل التطبيق|support|للدعم|copyright|©|"
    r"auto-renew|يتجدد|price|سعر|free trial|تجربة مجانية|pro\b|premium|"
    r"remove all ads|إزالة الإعلانات|restore|استعادة|موازي|black market|"
    r"parallel market|أهم مميزات", re.I)


def clean_line(ln):
    ln = EMOJI_RE.sub("", ln).strip(" \t-•*·✅⚡✨🛠️🎯📌⭐:：")
    ln = re.sub(r"\s+", " ", ln).strip()
    return ln


def benefits_from(description, short, locale, need=5):
    cand, seen = [], set()
    raw = lines_of(description)
    bullet = [ln for ln in raw if ln[:1] in "✅⚡✨🎯📌-•*"]
    for src in (bullet, raw):
        for ln in src:
            c = clean_line(ln)
            key = c.lower()[:60]
            if key in seen or not (15 <= len(c) <= 95):
                continue
            if SKIP_LINE.search(c) or BANNED_RE.search(c):
                continue
            if c.endswith((":", "：", "?", "؟")):
                continue
            if re.match(r"(why|how|features?|key features|المميزات|مميزات|"
                        r"özellikler|neden)\b", c, re.I):
                continue
            if re.match(r"\d+[.)]\s", c):
                continue
            if re.search(r"ميزات تطبيق|features of|öne çıkan özellikler|"
                         r"who this .* is for|لمن هذا التطبيق", c, re.I):
                continue
            if re.search(r"\b(and|or|with|for|to|the|a|an)$", c, re.I):
                continue
            if sum(ch.isalpha() for ch in c) < 10:
                continue
            if c.isupper() and len(c) > 25:
                continue
            seen.add(key)
            cand.append(c)
            if len(cand) >= need:
                return cand
    if short:
        for part in re.split(r"[.!؟?]\s+", short):
            c = clean_line(part)
            if 15 <= len(c) <= 95 and c.lower()[:60] not in seen \
                    and not SKIP_LINE.search(c):
                seen.add(c.lower()[:60]); cand.append(c)
                if len(cand) >= need:
                    return cand
    lang = (locale or "en").split("-")[0].lower()
    for f in l10n(locale)["fill"] + EXTRA_FILL.get(lang, EN_EXTRA):
        if len(cand) >= need:
            break
        if f.lower()[:60] not in seen:
            cand.append(f)
    return cand[:need]


def truncate(s, n):
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0].rstrip(" ,،؛;:")
    return cut or s[:n]


def build_notes(store, locale, description, short, version="", first=False):
    L = l10n(locale)
    bens = benefits_from(description, short, locale, need=5)
    bens = bens + [L["perf"]]
    for cap in (78, 68, 58, 48, 40):
        b = [truncate(x, cap) for x in bens]
        if store == "play":
            head = L["first_head"] if first else L["play_head"]
            icons = ["✅", "⚡", "✨", "🎯", "📌", "🛠️"]
            text = "\n".join([head, ""] +
                             [f"{icons[i]} {b[i]}" for i in range(6)] +
                             [L["rating"]])
        else:
            head = L["apple_head"].format(v=version or "1.0")
            text = "\n".join([head] + [f"- {x}" for x in b] +
                             [f"- {L['apple_rating']}"])
        if len(text) <= 495:
            return text
    return text[:495]


PERF_RE = re.compile(r"performance|bug fix|stability|أداء|إصلاح أخطاء|"
                     r"performans|hata düzelt|rendimiento|performances|"
                     r"leistung|desempenho|performa", re.I)


def repair_notes(store, locale, existing, description, short, version="",
                 first=False):
    """Minimal repair: preserve existing benefit lines, fix heading /
    count / rating / format. Full generation only from empty/one-line."""
    L = l10n(locale)
    kept = []
    for ln in lines_of(existing):
        if RATING_RE.search(ln) and len(lines_of(existing)) > 2:
            continue
        if FIRST_RE.search(ln) and len(clean_line(ln)) < 40:
            continue
        if re.search(r"what'?s new|ما الجديد|yenilikler|novedades|"
                     r"nouveautés|neuigkeiten|novidades|yang baru|apa yang baharu|"
                     r"small update|تحديث صغير|küçük güncelleme", ln, re.I) \
                and len(clean_line(ln)) < 45:
            continue
        c = clean_line(ln)
        # strip a leading "First release." sentence from a one-liner
        c = re.sub(r"^(first release|initial release|ilk sürüm|"
                   r"الإصدار الأول|إصدارنا الأول)[.!:]\s*", "", c, flags=re.I)
        if len(c) < 12 or GENERIC_RE.match(c):
            continue
        if BANNED_RE.search(c) or ARABIC_INDIC.search(c):
            continue
        if c.lower()[:60] not in [k.lower()[:60] for k in kept]:
            kept.append(c)
    bens = kept[:5]
    if len(bens) < 5:
        for b in benefits_from(description, short, locale, need=8):
            if len(bens) >= 5:
                break
            if b.lower()[:60] not in [k.lower()[:60] for k in bens]:
                bens.append(b)
    if not any(PERF_RE.search(b) for b in bens):
        bens = bens[:5] + [L["perf"]]
    else:
        bens = bens[:6]
        if len(bens) < 5:
            bens.append(L["perf"])
    for cap in (86, 78, 68, 58, 48, 40):
        b = [truncate(x, cap) for x in bens]
        if store == "play":
            head = L["first_head"] if first else L["play_head"]
            icons = ["✅", "⚡", "✨", "🎯", "📌", "🛠️"]
            text = "\n".join([head, ""] +
                             [f"{icons[i]} {b[i]}" for i in range(len(b))] +
                             [L["rating"]])
        else:
            head = L["apple_head"].format(v=version or "1.0")
            text = "\n".join([head] + [f"- {x}" for x in b] +
                             [f"- {L['apple_rating']}"])
        if len(text) <= 495:
            return text
    return text[:495]


# ---------------- Play ----------------
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"


class Play:
    def __init__(self):
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        info = json.loads(os.environ["PLAY_SA_JSON"])
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
        self.s = AuthorizedSession(creds)

    def req(self, method, url, body=None):
        r = self.s.request(method, url, json=body, timeout=60)
        if r.status_code == 429:
            print("HARD STOP 429 Play", flush=True)
            os._exit(2)
        try:
            d = r.json() if r.text else {}
        except Exception:
            d = {"raw": r.text[:400]}
        return r.status_code, d


def play_audit(play, slug, pkg):
    rec = {"slug": slug, "package": pkg, "store": "play"}
    st, ed = play.req("POST", f"{PB}/{pkg}/edits", {})
    if st != 200 or "id" not in ed:
        rec.update(record=False, status=st, error=str(ed)[:200])
        return rec
    eid = ed["id"]
    rec["record"] = True
    st, det = play.req("GET", f"{PB}/{pkg}/edits/{eid}/details")
    rec["default_language"] = det.get("defaultLanguage")
    st, li = play.req("GET", f"{PB}/{pkg}/edits/{eid}/listings")
    listings = li.get("listings") or []
    rec["listings"] = {x["language"]: {
        "title": x.get("title"), "short": x.get("shortDescription"),
        "full_len": len(x.get("fullDescription") or "")} for x in listings}
    rec["_desc"] = {x["language"]: x.get("fullDescription") or ""
                    for x in listings}
    st, tr = play.req("GET", f"{PB}/{pkg}/edits/{eid}/tracks/production")
    rels = tr.get("releases") or []
    rec["production"] = []
    for r in rels:
        notes = {n["language"]: n.get("text") or ""
                 for n in (r.get("releaseNotes") or [])}
        entry = {"name": r.get("name"), "status": r.get("status"),
                 "versionCodes": r.get("versionCodes"),
                 "userFraction": r.get("userFraction"),
                 "notes": notes, "issues": {}}
        for loc in sorted(set(listings_loc(listings)) | set(notes)):
            entry["issues"][loc] = classify(notes.get(loc, ""), "play",
                                            r.get("name") or "")
        entry["bad_locales"] = [loc for loc, iss in entry["issues"].items()
                                if iss]
        rec["production"].append(entry)
    stv, dv = play.req("POST", f"{PB}/{pkg}/edits/{eid}:validate", {})
    rec["validate_status"] = stv
    if stv != 200:
        rec["validate_error"] = str(dv)[:400]
    play.req("DELETE", f"{PB}/{pkg}/edits/{eid}")
    return rec


def listings_loc(listings):
    return [x["language"] for x in listings]


def play_apply(play, rec):
    """Fix bad notes on editable production release; send; read back."""
    slug, pkg = rec["slug"], rec["package"]
    rels = rec.get("production") or []
    bad = [r for r in rels if r["bad_locales"]]
    if not bad:
        return {"slug": slug, "action": "ok_no_bad_notes"}
    live = [r for r in bad if r["status"] in ("completed", "inProgress")]
    drafts = [r for r in bad if r["status"] == "draft"]
    has_completed = any(r["status"] in ("completed", "inProgress", "halted")
                        for r in rels)
    target, why = None, ""
    if live:
        target, why = live[0], "live_release_notes"
    elif drafts and not has_completed and rec.get("validate_status") != 200:
        target, why = drafts[0], "draft_not_sent_validate_fails"
    if target is None:
        return {"slug": slug, "action": "next_version_untouched",
                "reason": "draft_may_be_in_review_or_halted",
                "bad": [{"status": r["status"], "name": r["name"],
                         "bad_locales": r["bad_locales"]} for r in bad]}
    first = not has_completed
    new_notes = {}
    for loc in sorted(set(rec["listings"]) | set(target["notes"])):
        if loc in target["bad_locales"]:
            new_notes[loc] = repair_notes(
                "play", loc, target["notes"].get(loc, ""),
                rec["_desc"].get(loc, ""),
                (rec["listings"].get(loc) or {}).get("short"),
                target.get("name") or "", first=first)
        elif target["notes"].get(loc):
            new_notes[loc] = target["notes"][loc]
    st, ed = play.req("POST", f"{PB}/{pkg}/edits", {})
    if st != 200:
        return {"slug": slug, "action": "edit_failed", "status": st}
    eid = ed["id"]
    st, tr = play.req("GET", f"{PB}/{pkg}/edits/{eid}/tracks/production")
    cur = tr.get("releases") or []
    out_rels = []
    for r in cur:
        r2 = dict(r)
        if (r.get("status") == target["status"]
                and r.get("versionCodes") == target["versionCodes"]):
            r2["releaseNotes"] = [{"language": k, "text": v}
                                  for k, v in sorted(new_notes.items())]
        out_rels.append(r2)
    st, d = play.req("PUT", f"{PB}/{pkg}/edits/{eid}/tracks/production",
                     {"track": "production", "releases": out_rels})
    if st != 200:
        play.req("DELETE", f"{PB}/{pkg}/edits/{eid}")
        return {"slug": slug, "action": "track_put_failed", "status": st,
                "error": str(d)[:300], "why": why}
    stv, dv = play.req("POST", f"{PB}/{pkg}/edits/{eid}:validate", {})
    if stv != 200 and why == "live_release_notes":
        play.req("DELETE", f"{PB}/{pkg}/edits/{eid}")
        return {"slug": slug, "action": "validate_failed_not_sent",
                "status": stv, "error": str(dv)[:300], "why": why}
    stc, dc = play.req(
        "POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",
        {})
    sent = stc == 200
    if not sent:
        # preserve the corrected notes as unsent rather than losing them
        stt, dt = play.req(
            "POST",
            f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=true", {})
        return {"slug": slug, "action": "commit_send_failed_saved_unsent",
                "status": stc, "error": str(dc)[:300],
                "saved_unsent_status": stt, "why": why,
                "notes_chars": {k: len(v) for k, v in new_notes.items()}}
    # independent read-back
    rb = {}
    st2, ed2 = play.req("POST", f"{PB}/{pkg}/edits", {})
    if st2 == 200:
        eid2 = ed2["id"]
        st3, tr2 = play.req("GET",
                            f"{PB}/{pkg}/edits/{eid2}/tracks/production")
        for r in tr2.get("releases") or []:
            if r.get("versionCodes") == target["versionCodes"]:
                rb = {n["language"]: n.get("text") or ""
                      for n in (r.get("releaseNotes") or [])}
        play.req("DELETE", f"{PB}/{pkg}/edits/{eid2}")
    match = all(rb.get(k) == v for k, v in new_notes.items())
    still_bad = {loc: classify(t, "play", target.get("name") or "")
                 for loc, t in rb.items()}
    still_bad = {k: v for k, v in still_bad.items() if v}
    return {"slug": slug, "action": "fixed_sent_readback", "why": why,
            "release": target.get("name"), "status": target["status"],
            "versionCodes": target["versionCodes"],
            "locales_fixed": sorted(target["bad_locales"]),
            "notes_chars": {k: len(v) for k, v in new_notes.items()},
            "readback_exact_match": match, "readback_still_bad": still_bad}


# ---------------- Apple ----------------
def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class ASC:
    BASE = "https://api.appstoreconnect.apple.com"

    def __init__(self):
        self.token, self.at, self.calls = None, 0, 0
        self.statuses = Counter()

    def _token(self):
        if self.token and time.time() - self.at < 600:
            return self.token
        key = os.environ.get("ASC_KEY_P8") or ""
        if not key:
            raise SystemExit("ASC_KEY_P8 absent")
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, utils
        pem = key if "BEGIN" in key else (
            "-----BEGIN PRIVATE KEY-----\n" + key +
            "\n-----END PRIVATE KEY-----")
        priv = serialization.load_pem_private_key(pem.encode(), None)
        now = int(time.time())
        head = b64u(json.dumps({"alg": "ES256", "kid": ASC_KEY_ID,
                                "typ": "JWT"}).encode())
        pay = b64u(json.dumps({"iss": ASC_ISSUER, "iat": now,
                               "exp": now + 900,
                               "aud": "appstoreconnect-v1"}).encode())
        der = priv.sign(f"{head}.{pay}".encode(), ec.ECDSA(hashes.SHA256()))
        r, s = utils.decode_dss_signature(der)
        self.token = f"{head}.{pay}.{b64u(r.to_bytes(32,'big')+s.to_bytes(32,'big'))}"
        self.at = time.time()
        return self.token

    def call(self, method, path, body=None):
        url = path if path.startswith("http") else self.BASE + path
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self._token()}",
            "Accept": "application/json", "Content-Type": "application/json"})
        self.calls += 1
        time.sleep(0.12)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8", "replace")
                self.statuses[resp.status] += 1
                return resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            self.statuses[e.code] += 1
            if e.code == 429:
                print("HARD STOP 429 Apple", flush=True)
                os._exit(2)
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, {"raw": raw[:300]}
        except Exception as e:
            self.statuses[0] += 1
            return 0, {"error": type(e).__name__}

    def get_all(self, path, cap=400):
        items, url = [], path
        while url and len(items) < cap:
            st, d = self.call("GET", url)
            if st >= 400 or not isinstance(d, dict):
                return st, items, d
            items += d.get("data") or []
            url = (d.get("links") or {}).get("next")
        return 200, items, {}


def apple_audit(asc, slug, pkg, app):
    rec = {"slug": slug, "package": pkg, "store": "apple",
           "record": bool(app)}
    if not app:
        return rec
    aid = app["id"]
    rec["app_id"] = aid
    rec["name"] = (app.get("attributes") or {}).get("name")
    st, vers, d = asc.get_all(
        f"/v1/apps/{aid}/appStoreVersions?limit=10&filter[platform]=IOS"
        "&fields[appStoreVersions]=versionString,appStoreState,releaseType,"
        "createdDate,platform")
    rec["versions_status"] = st
    rec["versions"] = []
    picked = vers[:1]
    live = next((v for v in vers
                 if (v.get("attributes") or {}).get("appStoreState")
                 == "READY_FOR_SALE"), None)
    if live is not None and all(live["id"] != v["id"] for v in picked):
        picked.append(live)
    for v in picked:
        va = v.get("attributes") or {}
        entry = {"id": v["id"], "version": va.get("versionString"),
                 "state": va.get("appStoreState"),
                 "release_type": va.get("releaseType"),
                 "created": va.get("createdDate"), "locales": {}}
        st2, locs, d2 = asc.get_all(
            f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations"
            "?limit=50&fields[appStoreVersionLocalizations]=locale,whatsNew,"
            "description")
        entry["loc_status"] = st2
        for loc in locs:
            la = loc.get("attributes") or {}
            text = la.get("whatsNew") or ""
            entry["locales"][la.get("locale")] = {
                "id": loc["id"], "whats_new": text,
                "desc_len": len(la.get("description") or ""),
                "issues": classify(text, "apple", va.get("versionString"))}
            entry.setdefault("_desc", {})[la.get("locale")] = \
                la.get("description") or ""
        entry["bad_locales"] = [k for k, x in entry["locales"].items()
                                if x["issues"]]
        rec["versions"].append(entry)
    return rec


def apple_apply(asc, rec):
    slug = rec["slug"]
    if not rec.get("record"):
        return {"slug": slug, "action": "no_apple_record"}
    actions = []
    for v in rec["versions"]:
        if not v["bad_locales"]:
            continue
        state = v["state"]
        if state in APPLE_WAITING:
            actions.append({"version": v["version"], "state": state,
                            "action": "waiting_untouched_next_version",
                            "bad_locales": v["bad_locales"]})
            continue
        if state == "READY_FOR_SALE":
            # proven 2027-01-01 ykstytdeneme: PATCH whatsNew on live
            # version returns 409 STATE_ERROR "cannot be edited"
            actions.append({"version": v["version"], "state": state,
                            "action": "live_not_editable_next_version",
                            "bad_locales": v["bad_locales"]})
            continue
        if state not in APPLE_EDITABLE:
            actions.append({"version": v["version"], "state": state,
                            "action": "state_not_editable_next_version",
                            "bad_locales": v["bad_locales"]})
            continue
        fixed, failed = {}, {}
        for loc in v["bad_locales"]:
            info = v["locales"][loc]
            text = repair_notes("apple", loc, info["whats_new"],
                                v.get("_desc", {}).get(loc, ""), "",
                                v["version"])
            st, d = asc.call(
                "PATCH", f"/v1/appStoreVersionLocalizations/{info['id']}",
                {"data": {"type": "appStoreVersionLocalizations",
                          "id": info["id"],
                          "attributes": {"whatsNew": text}}})
            if st != 200:
                failed[loc] = {"status": st, "error": str(d)[:250]}
                continue
            st2, d2 = asc.call(
                "GET", f"/v1/appStoreVersionLocalizations/{info['id']}"
                "?fields[appStoreVersionLocalizations]=locale,whatsNew")
            rb = ((d2.get("data") or {}).get("attributes") or {}).get(
                "whatsNew") or ""
            fixed[loc] = {"chars": len(text), "readback_exact": rb == text,
                          "readback_issues": classify(rb, "apple",
                                                      v["version"])}
        actions.append({"version": v["version"], "state": state,
                        "action": "patched" if fixed else "patch_failed",
                        "fixed": fixed, "failed": failed})
    if not actions:
        return {"slug": slug, "action": "ok_no_bad_notes"}
    return {"slug": slug, "action": "processed", "versions": actions}


def strip_private(obj):
    if isinstance(obj, dict):
        return {str(k): strip_private(v) for k, v in obj.items()
                if not (isinstance(k, str) and k.startswith("_"))}
    if isinstance(obj, list):
        return [strip_private(x) for x in obj]
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["audit", "apply"], default="audit")
    ap.add_argument("--store", choices=["all", "play", "apple"], default="all")
    ap.add_argument("--slugs", default="")
    a = ap.parse_args()
    apps = worked()
    if a.slugs.strip():
        want = [x.strip() for x in a.slugs.split(",") if x.strip()]
        unknown = [x for x in want if x not in apps]
        if unknown:
            print(f"REFUSED unknown/external slugs: {unknown}", flush=True)
            return 1
        apps = {k: apps[k] for k in want}
    print(f"worked_guarded={len(apps)} excluded={sorted(EXCLUDE)} "
          f"mode={a.mode} store={a.store}", flush=True)
    report = {"mode": a.mode, "store": a.store, "worked": len(apps),
              "excluded": sorted(EXCLUDE), "play": [], "apple": [],
              "actions": []}

    if a.store in ("all", "play"):
        play = Play()
        for slug, pkg in sorted(apps.items()):
            rec = play_audit(play, slug, pkg)
            # candidate preview for bad locales (audit evidence)
            for r in rec.get("production") or []:
                r["candidate_chars"] = {}
                for loc in r["bad_locales"]:
                    cand = repair_notes(
                        "play", loc, r["notes"].get(loc, ""),
                        rec["_desc"].get(loc, ""),
                        (rec["listings"].get(loc) or {}).get("short"),
                        r.get("name") or "",
                        first=not any(x["status"] in
                                      ("completed", "inProgress", "halted")
                                      for x in rec["production"]))
                    r["candidate_chars"][loc] = len(cand)
                    r.setdefault("candidate_sample", {})[loc] = cand
            report["play"].append(rec)
            bad = [(r["status"], r["name"], r["bad_locales"])
                   for r in rec.get("production") or [] if r["bad_locales"]]
            print(f"PLAY {slug} record={rec.get('record')} "
                  f"prod={[(r['status'], r['name']) for r in rec.get('production') or []]} "
                  f"bad={bad} validate={rec.get('validate_status')}",
                  flush=True)
            if a.mode == "apply" and rec.get("record"):
                act = play_apply(play, rec)
                act["store"] = "play"
                report["actions"].append(act)
                print(f"PLAY_ACTION {json.dumps(act, ensure_ascii=False)}",
                      flush=True)

    if a.store in ("all", "apple"):
        asc = ASC()
        st, all_apps, d = asc.get_all(
            "/v1/apps?limit=200&fields[apps]=bundleId,name,primaryLocale")
        if st >= 400:
            print(f"Apple apps list failed {st} {str(d)[:300]}")
            return 1
        by_bundle, excluded = {}, 0
        guarded = {p: s for s, p in apps.items()}
        for app in all_apps:
            bundle = (app.get("attributes") or {}).get("bundleId")
            if bundle in guarded:
                by_bundle[bundle] = app
            else:
                excluded += 1
        report["apple_account_total"] = len(all_apps)
        report["apple_excluded_not_worked"] = excluded
        print(f"apple_total={len(all_apps)} matched={len(by_bundle)} "
              f"excluded_untouched={excluded}", flush=True)
        for slug, pkg in sorted(apps.items()):
            rec = apple_audit(asc, slug, pkg, by_bundle.get(pkg))
            for v in rec.get("versions") or []:
                v["candidate_sample"] = {
                    loc: repair_notes("apple", loc,
                                      v["locales"][loc]["whats_new"],
                                      v.get("_desc", {}).get(loc, ""), "",
                                      v["version"])
                    for loc in v["bad_locales"]}
            report["apple"].append(rec)
            bad = [(v["state"], v["version"], v["bad_locales"])
                   for v in rec.get("versions") or [] if v["bad_locales"]]
            print(f"APPLE {slug} record={rec.get('record')} bad={bad}",
                  flush=True)
            if a.mode == "apply" and rec.get("record"):
                act = apple_apply(asc, rec)
                act["store"] = "apple"
                report["actions"].append(act)
                print(f"APPLE_ACTION {json.dumps(act, ensure_ascii=False)}",
                      flush=True)
        report["apple_calls"] = asc.calls
        report["apple_statuses"] = dict(asc.statuses)

    # summary
    def play_bad(recs):
        return [r["slug"] for r in recs if any(
            x["bad_locales"] for x in r.get("production") or [])]
    def apple_bad(recs):
        return [r["slug"] for r in recs if any(
            v["bad_locales"] for v in r.get("versions") or [])]
    summary = {
        "mode": a.mode, "worked": len(apps),
        "play_records": sum(1 for r in report["play"] if r.get("record")),
        "play_no_record": [r["slug"] for r in report["play"]
                           if not r.get("record")],
        "play_bad_apps": play_bad(report["play"]),
        "apple_records": sum(1 for r in report["apple"] if r.get("record")),
        "apple_no_record": [r["slug"] for r in report["apple"]
                            if not r.get("record")],
        "apple_bad_apps": apple_bad(report["apple"]),
        "actions": report["actions"],
    }
    pc, ac = Counter(), Counter()
    for r in report["play"]:
        for rel in r.get("production") or []:
            for iss in rel["issues"].values():
                pc.update(i.split("=")[0].split("(")[0] for i in iss)
    for r in report["apple"]:
        for v in r.get("versions") or []:
            for loc in v["locales"].values():
                ac.update(i.split("=")[0].split("(")[0]
                          for i in loc["issues"])
    summary["play_issue_counts"] = dict(pc)
    summary["apple_issue_counts"] = dict(ac)
    report["summary"] = summary
    Path("release-notes-report.json").write_text(json.dumps(
        strip_private(report), ensure_ascii=False, indent=1))
    print("SUMMARY " + json.dumps(
        {k: v for k, v in summary.items() if k != "actions"},
        ensure_ascii=False), flush=True)
    if a.mode == "apply":
        print("ACTIONS " + json.dumps(summary["actions"],
                                      ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
