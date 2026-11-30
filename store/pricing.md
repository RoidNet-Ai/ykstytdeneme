# In-app products and prices (YKS TYT 2027 Soru Bankası)

Product IDs are defined in `lib/core/config/iap_config.dart` (prefix
`com.roidnet.ykstytdeneme`). Prices are owned by the store consoles and the
RevenueCat dashboard; the app reads price strings from the store and never
hardcodes them. This file is the catalog to create.

## Products to create

| Store product id | Type | Entitlement | Price (TRY) |
| --- | --- | --- | --- |
| com.roidnet.ykstytdeneme.pro_weekly | Auto-renewing subscription, weekly | pro | 99,99 TL |
| com.roidnet.ykstytdeneme.pro_monthly | Auto-renewing subscription, monthly | pro | 199,99 TL |
| com.roidnet.ykstytdeneme.pro_yearly | Auto-renewing subscription, yearly | pro | 1.499,99 TL |
| com.roidnet.ykstytdeneme.pro_lifetime | One-time (non-consumable) | pro | 2.999,99 TL |
| com.roidnet.ykstytdeneme.remove_ads | One-time (non-consumable) | no_ads | 249,99 TL |

All three subscriptions belong to one subscription group (Play: base plans of
one subscription, or three subscriptions in the same group; App Store: one
subscription group "Pro") so users can upgrade/downgrade. The one-time product
is a "support ongoing development" pack; never describe it as ad removal in
any store text.

RevenueCat: entitlement `pro` holds pro_weekly/pro_monthly/pro_yearly/pro_lifetime;
entitlement `no_ads` holds remove_ads. Offering `default` lists the three
subscriptions; offering `ad_removal` lists the one-time pack.

## Price rationale (competitor check, 30 Nov 2026)

- Krow (krow.com.tr/paketler/yks): free tier with ads and a daily question
  limit; Premium 249,99 TL/month, yearly 2.999,99 TL.
- Ark (arkyks.com/planlar): Pro 399,99 TL/month, yearly 2.649,99 TL.
- Akilli Soru (akillisoru.com/fiyatlar): free 2 sets/day; paid weekly
  "sinav haftasi" and one-time standard packs (prices not published on the
  page).

This app is a question bank without AI features, so it is priced under the
AI-assisted competitors: monthly 199,99 TL vs Krow 249,99 and Ark 399,99;
yearly 1.499,99 TL (about 125 TL/month, half of Krow yearly); a 99,99 TL
weekly entry point matches the "sinav haftasi" buying pattern; the one-time
249,99 TL support pack sits at one month of Krow Premium.

## Who does what

Done in this repo: product ids, entitlements, offering ids, paywall reads
live store prices.

Only the owner can do, before release:
1. Create the four products with the ids and prices above in Google Play
   Console (app com.roidnet.ykstytdeneme) and activate them.
2. Create the same in App Store Connect when the iOS record exists
   (subscriptions in one group, one non-consumable).
3. Add the products to the RevenueCat dashboard entitlements `pro` and
   `no_ads`, offerings `default` (weekly/monthly/yearly/lifetime) and
   `ad_removal`.
4. Build release with `--dart-define=RC_ANDROID_KEY=...`
   (`RC_IOS_KEY=...` on iOS); without keys purchases stay disabled and the
   paywall stays hidden, so the app is safe to ship either way.
