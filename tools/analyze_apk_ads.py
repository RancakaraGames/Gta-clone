#!/usr/bin/env python3
"""Static scan of APK files for high-confidence ad SDK fingerprints and identifiers."""
import json, re, sys
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])
patterns = {
    # Avoid generic AdView/InterstitialAd/RewardedAd tokens: other SDKs use these names too.
    "Google Mobile Ads / AdMob": [
        rb"com/google/android/gms/ads",
        rb"com\\.google\\.android\\.gms\\.ads",
        rb"MobileAds",
        rb"googleads\\.g\\.doubleclick\\.net",
        rb"pagead2\\.googlesyndication\\.com",
    ],
    "Unity Ads": [rb"com/unity3d/ads", rb"com\\.unity3d\\.ads", rb"UnityAds", rb"unityads\\.unity3d\\.com"],
    "AppLovin": [rb"com/applovin", rb"com\\.applovin", rb"applovin\\.com"],
    "ironSource / LevelPlay": [rb"com/ironsource", rb"com\\.ironsource", rb"ironsrc\\.com"],
    "Meta Audience Network": [rb"com/facebook/ads", rb"com\\.facebook\\.ads", rb"facebook\\.com/audiencenetwork"],
    "Start.io / StartApp": [rb"com/startapp", rb"startappservice\\.com"],
    "Pangle / TikTok Ads": [rb"com/bytedance/sdk/openadsdk", rb"pangle", rb"pangleglobal\\.com"],
    "Vungle": [rb"com/vungle", rb"vungle\\.com"],
    "Chartboost": [rb"com/chartboost", rb"chartboost\\.com"],
}
compiled = {k: [re.compile(p, re.I) for p in v] for k, v in patterns.items()}
id_patterns = {
    "AdMob App ID": re.compile(rb"ca-app-pub-[0-9]{10,20}~[0-9]{4,20}"),
    "AdMob Ad Unit ID": re.compile(rb"ca-app-pub-[0-9]{10,20}/[0-9]{4,20}"),
    "Unity Ads Game ID candidate": re.compile(rb"(?i)(?:gameId|game_id|unity_game_id)[^A-Za-z0-9]{0,12}([0-9]{5,12})"),
    "ironSource App Key candidate": re.compile(rb"(?i)(?:appKey|app_key|ironSourceAppKey)[^A-Za-z0-9]{0,12}([A-Fa-f0-9-]{16,40})"),
}
results, identifiers = [], []
files_scanned = 0
for p in root.rglob("*"):
    if not p.is_file():
        continue
    if p.name == "AndroidManifest.xml" or p.suffix.lower() == ".dex" or p.suffix.lower() in {".so", ".xml"}:
        files_scanned += 1
        try:
            data = p.read_bytes()
        except OSError:
            continue
        rel = p.relative_to(root).as_posix()
        for sdk, regs in compiled.items():
            hits = sorted({r.pattern.decode("ascii", "ignore") for r in regs if r.search(data)})
            if hits:
                results.append({"sdk": sdk, "file": rel, "fingerprints": hits})
        for label, regex in id_patterns.items():
            for match in regex.finditer(data):
                value = match.group(1) if match.lastindex else match.group(0)
                identifiers.append({"type": label, "value": value.decode("ascii", "ignore"), "file": rel})
summary = {}
for row in results:
    summary[row["sdk"]] = summary.get(row["sdk"], 0) + 1
report = {
    "scope": "Static signature and public identifier scan of APK manifest, DEX, XML and native libraries",
    "files_scanned": files_scanned,
    "sdk_fingerprint_matches": summary,
    "matches": results,
    "candidate_ad_identifiers": identifiers,
    "limitations": [
        "SDK fingerprints show embedded references, not proof that a network is active or serves ads.",
        "Generic AdView/InterstitialAd/RewardedAd class names are intentionally excluded to reduce cross-SDK false positives.",
        "Candidate identifiers must be validated in their SDK context; no identifier may be present in the APK.",
        "Obfuscated, encrypted, dynamically downloaded, or server-side ad configuration may not be visible.",
        "This scan does not reconstruct runtime ad call flows or prove that native IL2CPP code calls a bundled SDK."
    ]
}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps({"files_scanned": files_scanned, "sdk_fingerprint_matches": summary, "candidate_ad_identifiers": identifiers}, indent=2), flush=True)
