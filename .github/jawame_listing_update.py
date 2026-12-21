
"""Guarded Play listing text update for jawame.al.Duaa only (Muhammad decision 2026-12-21)."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
pkg = sys.argv[1]
assert pkg == "com.roidnet.jawame.al.Duaa", "guard: wrong package"
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token, "Content-Type": "application/json"}
API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + urllib.parse.quote(pkg)
def call(method, url, body=None):
    r = urllib.request.Request(url, method=method, headers=H,
                               data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8","replace")[:600]}
AR_FULL = """جوامع الدعاء يجمع لك أدعية من القرآن الكريم والسنة النبوية في مكان واحد، مع مسبحة إلكترونية بسيطة لعد الأذكار.

ما الذي تجده في التطبيق؟
• أدعية من القرآن الكريم
• أدعية النبي صلى الله عليه وسلم
• أدعية الأنبياء
• دعاء ختم القرآن
• أدعية للميت والمريض
• أدعية الزواج والشفاء
• أذكار بعد الصلاة
• أسماء الله الحسنى
• تصنيفات كثيرة تصل إليها بسرعة

المسبحة الإلكترونية:
اضغط في أي مكان على الشاشة لعد الذكر، ببساطة وبدون تعقيد.

يعمل التطبيق بدون اتصال بالإنترنت، حتى تكون الأدعية معك في أي وقت وأي مكان.

واجهة بسيطة وخط واضح، مناسبة للجميع.

للتواصل والدعم: info@roidnet.com"""
EN_FULL = """Jawame Al-Duaa brings together duas from the Quran and the Sunnah in one place, with a simple electronic tasbih counter for your daily dhikr.

Inside the app:
• Duas from the Quran
• Duas of the Prophet (peace be upon him)
• Duas of the prophets
• Dua for completing the Quran
• Duas for the deceased and the sick
• Duas for marriage and healing
• Adhkar after prayer
• The 99 names of Allah
• Many categories, easy to reach

Electronic tasbih:
Tap anywhere on the screen to count your dhikr, simply and without fuss.

The app works without an internet connection, so your duas are with you anytime, anywhere.

A simple interface with a clear font, made for everyone.

Contact and support: info@roidnet.com"""
LISTINGS = {
  "ar": {"language": "ar", "title": "جوامع الدعاء: أدعية ومسبحة",
         "shortDescription": "أدعية من القرآن والسنة ومسبحة إلكترونية، تعمل بدون اتصال بالإنترنت",
         "fullDescription": AR_FULL},
  "en-US": {"language": "en-US", "title": "Jawame Al-Duaa: Duas & Tasbih",
            "shortDescription": "Daily duas from Quran and Sunnah with a simple electronic tasbih",
            "fullDescription": EN_FULL},
}
for lang, item in LISTINGS.items():
    assert len(item["title"]) <= 30, (lang, len(item["title"]))
    assert len(item["shortDescription"]) <= 80, (lang, len(item["shortDescription"]))
st, edit = call("POST", API + "/edits", {})
print("EDIT", st); assert st == 200, edit
eid = edit["id"]
for lang, item in LISTINGS.items():
    st, d = call("PUT", f"{API}/edits/{eid}/listings/{lang}", item)
    print("LISTING_PUT", lang, st, d.get("title") if st == 200 else d)
    assert st == 200, d
st, d = call("POST", f"{API}/edits/{eid}:validate", {})
print("VALIDATE", st, d if st != 200 else "")
assert st == 200, d
st, d = call("POST", f"{API}/edits/{eid}:commit?changesNotSentForReview=false", {})
print("COMMIT_SEND_FOR_REVIEW", st, d if st != 200 else d.get("id"))
assert st == 200, d
# independent read-back in a fresh edit
st, edit2 = call("POST", API + "/edits", {}); eid2 = edit2["id"]
st, lst = call("GET", f"{API}/edits/{eid2}/listings")
for item in lst.get("listings") or []:
    print("READBACK", item.get("language"), "|", item.get("title"), "|", item.get("shortDescription"),
          "| full_len", len(item.get("fullDescription") or ""))
st, _ = call("DELETE", f"{API}/edits/{eid2}")
print("READBACK_EDIT_DELETED", st)
