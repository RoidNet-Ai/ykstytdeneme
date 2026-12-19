# pinkwallpaper App Store images

`generated/` is the App Store set for com.roidnet.pinkwallpaper, composed from the
real screens in `raw/` by `.github/workflows/ios_pinkwallpaper_assets.yml`.

- en-US and ar-SA, 10 screenshots per display type (APP_IPHONE_69 1320x2868,
  APP_IPHONE_67 1290x2796, APP_IPHONE_65 1242x2688, APP_IPAD_PRO_3GEN_129 2064x2752)
  plus `header.png` 3840x1646 and `search.png` 3840x2560: 84 PNGs per build.
- Apple guideline 2.3.7: no price, free, discount or offer reference anywhere in the
  images. Keep the CAPTIONS table free of those words and keep any screenshot that
  shows a premium, price or gift row out of the set. Frame 07 uses `language.png`
  because `settings2.png` (the settings list) shows the "Get Your Gift" row; frame 09
  uses `viewer3.png`.
- Regenerate with the workflow (mode inspect/apply composes from `raw/`), or run the
  compose code from the workflow locally against this folder.
