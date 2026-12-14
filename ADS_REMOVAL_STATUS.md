# Game build without ads — cleanup in progress

This branch is the isolated target for removing the original advertising integrations.

- Branch: `game-no-ads`
- Base commit: `e04e8c82b4e6ed90762f1dc03a05bed158ab6e9c`
- Goal: remove all original ad networks and verify the resulting Android build contains no active ad integrations.
- New AdMob units must NOT be added until the no-ads build passes static and runtime verification.

## Important current status

**Not yet ad-free.** The APK scan found SDK fingerprints for Google Mobile Ads, Unity Ads, AppLovin, ironSource/LevelPlay, Meta Audience Network, Pangle, Vungle and Chartboost. Fingerprints alone do not prove that every SDK serves ads.

The recovered Unity project is a best-effort asset/scene reconstruction from an IL2CPP APK, not the original editable Unity source project. Removing SDK strings or deleting files from the recovered asset export would not prove that ads are removed from the APK. The ad integrations must be traced to their Android/Unity plugin and native/IL2CPP call sites, then removed from a buildable source project and verified in a rebuilt APK.

## Acceptance checks before adding our AdMob

1. Inventory SDK packages, manifest components, initialization and show/load call sites.
2. Identify which integrations are called by the game versus merely bundled.
3. Remove/disable all original ad integrations in the actual build source.
4. Build and install a test APK.
5. Re-scan the APK and inspect runtime behavior; no old ad provider may initialize or show an ad.
6. Only after those checks pass, add the user's AdMob App ID and banner/interstitial/rewarded unit IDs.

Do not mark this branch ad-free until all checks pass.
