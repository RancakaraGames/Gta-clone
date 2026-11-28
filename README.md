# ROYALPLAY — Fishing Frenzy Mod Project

This repository is the Unity workspace for the RoyalPlay reconstruction effort.

- Original reference: Fishing Frenzy: Sea World
- Engine: Unity
- Version detected in supplied APK: 2022.3.62f2
- Android data identifier observed in companion archive: `com.weile.bygame`
- Current status: clean Unity foundation plus APK inspection notes; not yet a playable reconstruction.

The supplied APK uses IL2CPP and contains compiled game data. The companion archive contains 73 Unity AssetBundles. These are useful for asset inspection, but they are not the original editable Unity source project.

## Open

1. Install Unity Hub and Unity Editor 2022.3.62f2 (or a compatible 2022.3 LTS release).
2. Clone this repository and open its folder in Unity Hub.
3. Gameplay and scenes still need to be reconstructed.

## Documentation

- [APK inspection findings](Documentation/APK_INSPECTION.md)

## Roadmap

- [x] Inspect Unity version and IL2CPP status.
- [x] Inventory the companion archive and runtime stage names.
- [ ] Extract and catalog textures, sprites, audio, and other Unity assets.
- [ ] Rebuild editable scenes and prefabs.
- [ ] Implement RoyalPlay branding and gameplay systems.
- [ ] Build and test Android.

Do not commit the original APK, proprietary asset bundles, credentials, or player data to this public repository. Keep your original APK backup locally.
