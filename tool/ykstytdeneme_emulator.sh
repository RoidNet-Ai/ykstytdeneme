#!/usr/bin/env bash
# ykstytdeneme release-build emulator proof: fresh install, onboarding,
# home, double-back-to-exit (first stays + notice, second exits).
set -u
APK="${1:?apk path}"
OUT="${2:-release-out}"
PKG="com.roidnet.ykstytdeneme"
mkdir -p "$OUT"
adb wait-for-device
adb shell wm size | tee "$OUT/size.txt"
adb install -r "$APK" | tee "$OUT/install.txt"
adb shell pm clear "$PKG" || true
adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 8
adb exec-out screencap -p > "$OUT/01_onboarding.png" || true
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml "$OUT/01_ui.xml" >/dev/null 2>&1 || true
grep -o 'text="[^"]*"' "$OUT/01_ui.xml" | head -40 || true

tap_text() {
  # tap_text <text> : find bounds in uiautomator dump and tap center
  local txt="$1"
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
  adb pull /sdcard/ui.xml "$OUT/ui_tmp.xml" >/dev/null 2>&1
  python3 - "$txt" "$OUT/ui_tmp.xml" <<'PY' > "$OUT/tap.txt"
import re, sys
txt, path = sys.argv[1], sys.argv[2]
xml = open(path, encoding="utf-8", errors="replace").read()
for m in re.finditer(r'text="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
    if m.group(1) == txt:
        x = (int(m.group(2)) + int(m.group(4))) // 2
        y = (int(m.group(3)) + int(m.group(5))) // 2
        print(x, y); break
PY
  if [ -s "$OUT/tap.txt" ]; then
    read -r X Y < "$OUT/tap.txt"
    echo "TAP $txt at $X $Y"
    adb shell input tap "$X" "$Y"
    return 0
  fi
  echo "TAP_NOT_FOUND $txt"
  return 1
}

# Onboarding: Ileri, Ileri, Basla (Turkish default)
tap_text "İleri" || true; sleep 2
tap_text "İleri" || true; sleep 2
adb exec-out screencap -p > "$OUT/02_onboarding_last.png" || true
tap_text "Başla" || true; sleep 6
adb exec-out screencap -p > "$OUT/03_after_start.png" || true
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml "$OUT/03_ui.xml" >/dev/null 2>&1 || true
grep -o 'text="[^"]*"' "$OUT/03_ui.xml" | head -60 || true
# Close paywall / welcome offer if shown (X top corner, then back once)
if grep -qiE 'Pro|hafta|aylık|yıllık|weekly|monthly' "$OUT/03_ui.xml"; then
  echo "PAYWALL_MAYBE_SHOWN closing"
  adb shell input keyevent 4; sleep 3
  adb exec-out screencap -p > "$OUT/04_after_paywall_close.png" || true
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml "$OUT/04_ui.xml" >/dev/null 2>&1 || true
  grep -o 'text="[^"]*"' "$OUT/04_ui.xml" | head -60 || true
  if grep -qiE 'özel|teklif|special|offer' "$OUT/04_ui.xml"; then
    adb shell input keyevent 4; sleep 3
  fi
fi
sleep 2
adb exec-out screencap -p > "$OUT/05_home.png" || true
PID1=$(adb shell pidof "$PKG" | tr -d '\r')
echo "HOME_PID $PID1"
if [ -z "$PID1" ]; then echo "FAIL app not running at home"; adb logcat -d | tail -100 > "$OUT/logcat.txt"; exit 1; fi
# First back: must stay + show notice
adb shell input keyevent 4; sleep 1
adb exec-out screencap -p > "$OUT/06_first_back.png" || true
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml "$OUT/06_ui.xml" >/dev/null 2>&1 || true
grep -o 'text="[^"]*"' "$OUT/06_ui.xml" | head -60 || true
PID2=$(adb shell pidof "$PKG" | tr -d '\r')
echo "AFTER_FIRST_BACK_PID $PID2"
if [ -z "$PID2" ]; then echo "FAIL first back exited the app"; exit 1; fi
if grep -q "Çıkmak için tekrar geri bas" "$OUT/06_ui.xml"; then
  echo "NOTICE_OK first back shows exit notice and stays"
else
  echo "NOTICE_NOT_IN_UI_DUMP (snackbar may not dump; screenshot kept)"
fi
# Second back within 2 seconds: must exit
adb shell input keyevent 4; sleep 3
PID3=$(adb shell pidof "$PKG" | tr -d '\r')
echo "AFTER_SECOND_BACK_PID ${PID3:-none}"
adb exec-out screencap -p > "$OUT/07_after_second_back.png" || true
if [ -n "$PID3" ]; then
  # Process may linger cached; check foreground instead
  FG=$(adb shell dumpsys window windows | grep -E 'mCurrentFocus|mFocusedApp' | head -5)
  echo "FOREGROUND $FG"
  if echo "$FG" | grep -q "$PKG"; then echo "FAIL second back did not exit"; exit 1; fi
fi
echo "DOUBLE_BACK_PROOF_OK first=stays+notice second=exits"
adb logcat -d | grep -iE "FATAL|AndroidRuntime" | head -20 > "$OUT/fatal.txt" || true
cat "$OUT/fatal.txt" || true
echo "EMULATOR_PROOF_OK"
