# Publishing to the App Store

| Workflow | What it does |
| --- | --- |
| `.github/workflows/ios-build.yml` | builds a signed `.ipa` on a macOS runner and uploads it as the `ipa` artifact |
| `.github/workflows/ios_publish.yml` | takes that artifact and puts it, with the store copy, into App Store Connect |

`ios_publish.yml` runs when `iOS build` finishes, or by hand (`run_id` picks an
older build run, `skip_build` publishes only text). The work is
`tools/ios/asc_publish.py`:

- **text** from `fastlane/metadata/<locale>/*.txt` (or `fastlane/metadata/ios/<locale>/`
  where a repo uses that layout) - `description.txt`, `keywords.txt`, `support_url.txt`,
  `marketing_url.txt`, `promotional_text.txt`, `release_notes.txt` for the version, and
  `name.txt`, `subtitle.txt`, `privacy_url.txt` for the app info.
- **screenshots** from `store/ios/screenshots/<locale>/<DISPLAY_TYPE>/*.png`. A set is
  replaced only when that folder holds PNGs, so an empty tree leaves the store alone.
- **the build** uploaded, waited for until `VALID`, and attached to the version that
  `pubspec.yaml` names.

Re-running is safe: a build number App Store Connect already has is attached rather
than uploaded again, and metadata that already matches is not written.

## Secrets

Already in the repo: `IOS_KEY_A`, `IOS_KEY_B`, `CERT_PEM_B64`, `PROFILE_B64`,
`RC_IOS_KEY`, `ADMOB_*_IOS`, `ADMOB_APP_ID_IOS` (all for the build), and `ASC_KEY_P8`
(the App Store Connect API key, `.p8`, whole file) for the publish.

The key id (`XNCL6YSP92`) and issuer id are not secret and are in both workflows.

## Not automated

Review submission, and the declarations (age rating, content rights, pricing, export
compliance) that are answered once per app in App Store Connect.
