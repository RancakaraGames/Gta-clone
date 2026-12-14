#!/usr/bin/env python3
"""Static scan an extracted Android APK for common advertising SDK fingerprints."""
import json, re, sys
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])
patterns = {
    "Google AdMob / Google Mobile Ads": [
        rb"com/google/android/gms/ads", rb"com\.google\.android\.gms\.ads",
        rb"MobileAds", rb"AdView", rb"InterstitialAd", rb"RewardedAd",
        rb"googleads\.g\.doubleclick\.net", rb"pagead2\.googlesyndication\.com",
    ],
    "Unity Ads": [
        rb"com/unity3d/ads", rb"com\.unity3d\.ads", rb"UnityAds",
        rb"unityads\.unity3d\.com",
    ],
    "AppLovin": [
        rb"com/applovin", rb"com\.applovin", rb"applovin\.com",
    ],
    "ironSource / LevelPlay": [
        rb"com/ironsource", rb"com\.ironsource", rb"ironsrc\.com",
    ],
    "Meta Audience Network": [
        rb"com/facebook/ads", rb"com\.facebook\.ads", rb"facebook\.com/audiencenetwork",
    ],
    "Start.io / StartApp": [
        rb"com/startapp", rb"startappservice\.com",
    ],
    "Pangle / TikTok Ads": [
        rb"com/bytedance/sdk/openadsdk", rb"pangle", rb"pangleglobal\.com",
    ],
    "Vungle": [rb"com/vungle", rb"vungle\.com"],
    "Chartboost": [rb"com/chartboost", rb"chartboost\.com"],
}
compiled = {k: [re.compile(p, re.I) for p in v] for k, v in patterns.items()}
results = []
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
        for sdk, regs in compiled.items():
            hits = sorted({r.pattern.decode("ascii", "ignore") for r in regs if r.search(data)})
            if hits:
                results.append({"sdk": sdk, "file": p.relative_to(root).as_posix(), "fingerprints": hits})
summary = {}
for row in results:
    summary[row["sdk"]] = summary.get(row["sdk"], 0) + 1
report = {
    "scope": "Static string/signature scan of APK AndroidManifest, DEX, XML and native library files",
    "files_scanned": files_scanned,
    "sdk_fingerprint_matches": summary,
    "matches": results,
    "limitations": [
        "A fingerprint match indicates a library or string reference, not proof that ads are displayed.",
        "No match does not rule out dynamically downloaded code, obfuscated SDKs, or server-side ads.",
        "The manifest is binary XML in many APKs; this scan does not fully decode manifest permissions or declared components."
    ]
}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps({"files_scanned": files_scanned, "sdk_fingerprint_matches": summary}, indent=2), flush=True)
