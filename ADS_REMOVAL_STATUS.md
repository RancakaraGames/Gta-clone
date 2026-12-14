# Game build without ads — cleanup in progress

This branch is the isolated target for removing every original advertising integration.

- Branch: `game-no-ads`
- Base recovery commit: `e04e8c82b4e6ed90762f1dc03a05bed158ab6e9c`
- Goal: remove all ad integrations and verify a rebuilt Android APK contains no active ad SDKs.
- Do not add the owner's AdMob IDs to this branch.

## Deep APK inventory — 2026-12-14

GitHub Actions run: [Deep APK ad inventory #6](https://github.com/RancakaraGames/Gta-clone/actions/runs/49370961481)

Findings from JADX and decoded AndroidManifest.xml:

- Unity Ads package classes: 738 decompiled Java files.
- ironSource Ad Quality package classes: 1,146 decompiled Java files. This proves the Ad Quality component is bundled, but does not by itself prove the full ironSource mediation SDK or ad serving is active.
- Manifest declares `com.unity3d.services.core.configuration.AdsSdkInitializer`.
- Manifest contains `com.unity3d.ads.adplayer.FullScreenWebViewDisplay`.
- Manifest includes the Google Advertising ID permission (`com.google.android.gms.permission.AD_ID`).
- The scan did not find Google Mobile Ads package classes or AdMob App/Ad Unit IDs in the decompiled Java/XML scan.
- No Unity Game ID or ironSource App Key was extracted by the current identifier patterns.

The first report's generic AdMob interstitial/rewarded labels were false positives: they matched deprecated Unity Ads methods in `com.unity3d.ads.UnityAds`. Treat those entries as Unity Ads API code, not evidence of AdMob. The Unity Ads `load` and `show` methods are present in the SDK implementation; this alone does not establish that game code calls them.

## Important limitations

**This APK is not verified ad-free.** Bundled SDK code and manifest declarations are evidence of embedded components, not proof of runtime ad delivery or of which provider served a particular impression. The scan may not reveal calls compiled into native IL2CPP code, reflection, remote configuration, encrypted strings, or dynamically downloaded modules. Runtime testing is required.

The repository currently contains the APK, recovered Assets and scene-builder scripts; it does not contain a complete Unity project. The recovered export is a best-effort asset/scene reconstruction from an IL2CPP APK, not the original editable Unity source project. Deleting SDK files from this partial export or editing the APK manifest alone would not be a safe or reliable removal.

## Required path to a verified no-ads APK

1. Obtain or locate the complete, buildable Unity source project (including `ProjectSettings`, `Packages`, Android plugin sources and game scripts).
2. Trace the Unity Ads and ironSource-related integrations, plus any other provider found in native/IL2CPP assets.
3. Remove the old ad SDKs, manifest entries, initialization and ad call sites from that build source.
4. Build and install a test APK.
5. Re-scan the APK and test it at runtime; no old ad provider may initialize or show ads.
6. Mark this branch complete only after the rebuilt APK passes those checks.

Do not claim this branch is ad-free until the rebuilt APK is verified.
