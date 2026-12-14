#!/usr/bin/env python3
import json, re, sys, zipfile
from pathlib import Path
from collections import Counter, defaultdict

APK_ROOT = Path(sys.argv[1])
ANALYSIS_ROOT = Path(sys.argv[2])
OUT = Path(sys.argv[3])
VENDORS = {
    "Google Mobile Ads": ("com/google/android/gms/ads/", "com/google/ads/"),
    "Unity Ads": ("com/unity3d/ads/", "com/unity3d/services/"),
    "AppLovin": ("com/applovin/",),
    "ironSource": ("com/ironsource/", "com/unity3d/mediation/"),
    "Meta Audience Network": ("com/facebook/ads/",),
    "Pangle": ("com/bytedance/sdk/openadsdk/", "com/pangle/"),
    "Vungle": ("com/vungle/",),
    "Chartboost": ("com/chartboost/",),
    "Mintegral": ("com/mbridge/msdk/",),
    "InMobi": ("com/inmobi/",),
}
ID_PATTERNS = {
    "AdMob App ID": rb"ca-app-pub-[0-9]{10,20}~[0-9]{4,20}",
    "AdMob Ad Unit ID": rb"ca-app-pub-[0-9]{10,20}/[0-9]{4,20}",
    "Unity placement/game id": rb"(?i)(?:placementId|gameId|game_id)[^A-Za-z0-9]{0,20}[A-Za-z0-9_-]{5,40}",
}
CALL_PATTERNS = {
    "AdMob initialize": r"\bMobileAds\s*\.\s*initialize\b",
    "AdMob interstitial load": r"\bInterstitialAd\s*\.\s*load\b",
    "AdMob rewarded load": r"\bRewardedAd\s*\.\s*load\b",
    "Unity initialize": r"\bUnityAds\s*\.\s*initialize\b",
    "Unity load": r"\bUnityAds\s*\.\s*load\b",
    "Unity show": r"\bUnityAds\s*\.\s*show\b",
}

def scan(apk):
    sdk_files, sdk_examples = Counter(), defaultdict(list)
    calls, ids, native, archive_entries = [], [], [], []
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        archive_entries = [n for n in names if n.endswith((".dex", ".so")) or "global-metadata" in n or n.endswith("AndroidManifest.xml")]
        for n in names:
            if n.endswith((".so", ".dat")) and (".so" in n or "global-metadata" in n):
                try:
                    data = z.read(n)
                except Exception:
                    continue
                for label, pat in ID_PATTERNS.items():
                    for m in re.finditer(pat, data):
                        ids.append({"type": label, "value": m.group(0).decode("ascii", "replace"), "file": n})
                if any(x in n.lower() for x in ("il2cpp", "metadata")):
                    native.append({"file": n, "size": z.getinfo(n).file_size})
    jadx = ANALYSIS_ROOT / (apk.stem.replace(" ", "_") + "_jadx") / "sources"
    if jadx.exists():
        for p in jadx.rglob("*.java"):
            rel = p.as_posix()
            for vendor, prefixes in VENDORS.items():
                if any(x in rel for x in prefixes):
                    sdk_files[vendor] += 1
                    if len(sdk_examples[vendor]) < 5:
                        sdk_examples[vendor].append(rel)
            try:
                src = p.read_text(errors="ignore")
            except OSError:
                continue
            for label, pat in CALL_PATTERNS.items():
                for m in re.finditer(pat, src):
                    calls.append({
                        "api": label,
                        "file": rel,
                        "line": src.count("\n", 0, m.start()) + 1,
                        "package_is_vendor_sdk": any(v in rel for ps in VENDORS.values() for v in ps),
                        "context": src[max(0, m.start()-100):m.end()+160].replace("\n", " ")[:360],
                    })
            for label, pat in ID_PATTERNS.items():
                text_pat = pat.decode("ascii")
                for m in re.finditer(text_pat, src):
                    ids.append({"type": label, "value": m.group(0), "file": rel})
    return {
        "apk": apk.name,
        "size_bytes": apk.stat().st_size,
        "archive_entry_count": len(archive_entries),
        "native_il2cpp_files": native,
        "sdk_java_file_counts": dict(sdk_files),
        "sdk_examples": dict(sdk_examples),
        "api_call_references": calls[:1500],
        "candidate_ad_identifiers": ids[:1000],
        "limitations": [
            "SDK classes inside an APK do not prove that the game calls that SDK at runtime.",
            "References in decompiled Java may be SDK internals rather than game call sites.",
            "Unity IL2CPP game logic is native and cannot be reliably reconstructed from JADX Java output alone.",
            "Runtime logs or network observation are required to prove which provider serves impressions."
        ],
    }

def main():
    apks = sorted(APK_ROOT.glob("*.apk"))
    reports = [scan(p) for p in apks]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"reports": reports}, indent=2), encoding="utf-8")
    for r in reports:
        print(json.dumps({
            "apk": r["apk"],
            "size_bytes": r["size_bytes"],
            "native_il2cpp_files": r["native_il2cpp_files"],
            "sdk_java_file_counts": r["sdk_java_file_counts"],
            "api_call_references": len(r["api_call_references"]),
            "candidate_ad_identifiers": len(r["candidate_ad_identifiers"]),
        }, indent=2))
if __name__ == "__main__":
    main()
