# nusuk.hajj.omra iOS build + upload (ready to copy)

Prepared in `RoidNet-Ai/ykstytdeneme` while another worker owns the nusuk
repo. Nothing here runs in ykstytdeneme; copy into the nusuk repo when
that lane is free. Adapted from the proven `migrainediary`
`ios_publish.yml` (submitted 2026-12-25): manual signing pinned to the
existing distribution certificate `ZJCMV85R8V`, certificate inventory
snapshotted before/after and verified unchanged, no automatic/cloud
signing, no `allowProvisioningUpdates`, never create/revoke a
certificate, fail closed if the pinned certificate or `IOS_KEY_A/B`
secrets are absent. The `com.roidnet.nusuk.hajj.omra appstore ci`
profile is reused, created once only if missing (if the app already
has an App Store profile under another name, set `PROFILE_NAME` in the
workflow to that name instead).

## Copy destinations (nusuk repo)

| File here | Destination in nusuk repo |
| --- | --- |
| `ios_publish.yml` | `.github/workflows/ios_publish.yml` |
| `asc_upload_build.py` | `tools/ios/asc_upload_build.py` |
| `asc_cert_snapshot.py` | `tools/ios/asc_cert_snapshot.py` |
| `PrivacyInfo.xcprivacy` | `ios/Runner/PrivacyInfo.xcprivacy` (only if absent/different; must be in the Runner target's resources) |

`PrivacyInfo.xcprivacy` is the fleet no-tracking manifest: exactly 9
collected-data types, all Not Linked, Tracking No,
`NSPrivacyTracking=false`, empty tracking domains (ads + RevenueCat).
The workflow inspects the built IPA itself and fails if
`NSUserTrackingUsageDescription` appears in `Info.plist` or any
`.lproj/InfoPlist.strings`, or the bundled manifest differs.

## Pre-flight checks in the nusuk repo (before first run)

1. Bundle id in `ios/Runner.xcodeproj` is exactly
   `com.roidnet.nusuk.hajj.omra`; pubspec version is `2.0.5+1057`
   (workflow defaults; inputs can override).
2. RevenueCat iOS key wiring: the workflow fails if no `appl_` key is
   in the App binary. If the nusuk repo injects it via `--dart-define`
   or a secret instead of code, add that define/secret to the
   `flutter build ios` step first — never ship an empty key.
3. AdMob iOS app id wiring: the workflow fails if
   `GADApplicationIdentifier` is missing or Google's test id. Verify
   the real nusuk iOS AdMob app id is committed (xcconfig/Info.plist)
   or injected, and ad unit ids are the real ones, non-personalized
   requests, no ATT prompt, no `NSUserTrackingUsageDescription`
   anywhere in `ios/`.
4. Org/repo secrets reach the nusuk repo: `ASC_KEY_P8`, `IOS_KEY_A`,
   `IOS_KEY_B`. The workflow checks presence first and stops; do not
   work around a missing secret by creating a certificate.
5. `PrivacyInfo.xcprivacy` is a member of the Runner target (check
   `project.pbxproj`); a file on disk that is not in the target will
   not be in the IPA and the IPA check will fail.

## Order of operations (Apple lane)

1. `nusuk_apple.yml` in ykstytdeneme, mode `inspect` (read-only).
2. Mode `prepare` — creates version 2.0.5 in App Store Connect
   (the upload helper refuses to create a version, it must exist),
   fixes metadata/territories/IAP. Supply `iap_screenshot_path` or
   `iap_screenshot_url` with a real remove-ads/paywall capture.
3. This `ios_publish.yml` in the nusuk repo — builds 2.0.5+1057,
   verifies the IPA (identity, version, AdMob, RevenueCat key,
   no-tracking manifest), uploads to ASC/TestFlight, attaches the
   build to 2.0.5, forces `AFTER_APPROVAL`. Never submits.
4. `nusuk_apple.yml` mode `prepare` again (idempotent; attaches/verifies
   build, read-back), then mode `submit` — one review submission with
   version + IAP version, read back `WAITING_FOR_REVIEW`.

Release is always automatic after approval (`AFTER_APPROVAL`), never
MANUAL.
