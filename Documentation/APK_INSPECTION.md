# APK inspection notes

These notes are based on the supplied `Fishing Frenzy_ Sea World.apk` and `com.weile.bygame.zip`. They are an inventory, not a recovered Unity source project.

## Confirmed technical details

- Unity editor/runtime version string: `2022.3.62f2`.
- Scripting backend: IL2CPP; the APK includes `global-metadata.dat`.
- The companion data archive identifies its Android data directory as `com.weile.bygame`.
- The archive contains 73 files with the `.unity3d` extension.
- The archive's version metadata lists a Build bundle at version `191`.
- The APK contains Unity player data and managed metadata, but not the original editable C# project, scenes, prefabs, or project settings in a form that can simply be reopened as the source project.

## Runtime structure observed in the supplied client log

The log reports successful registration of these stages:

- `LauncherStage`
- `LoginStage`
- `HallStage`
- `BattleStage`
- `EmptyStage`
- `TestStage`

It also reports a tutorial room with ID `910000001`, using the behavior-graph config path `Assets/GameData/Actions/910000001.bhvr`. A separate room ID `910000002` is mentioned in a warning that its download group was not found.

The log reports 54 battle instruction processors installed. Examples include fish spawning, score updates, score settlement, scoreboards, and behavior-graph startup. This confirms that the game has a substantial battle/fishing runtime; it does not provide the complete implementation of those systems.

## What this means for RoyalPlay

The best next step is to inventory and extract inspectable textures, sprites, audio, and other Unity objects from the supplied bundles, then recreate a clean Unity project around the assets and behavior that can legitimately be reused.

The existing repository is only a clean Unity foundation. No playable Fishing Frenzy reconstruction has been created yet. The APK and proprietary bundle files are intentionally not stored in this public repository.

## Next technical tasks

1. Parse the Unity AssetBundles and produce an asset inventory.
2. Identify the title, lobby, room, cannon, fish, and UI resources.
3. Rebuild scenes and prefabs in an editable Unity project.
4. Implement RoyalPlay branding and gameplay systems in original project scripts.
5. Build and test an Android package.

## Important limitations

- IL2CPP metadata and runtime logs are useful for analysis, but are not the original source code.
- AssetBundle extraction may recover serialized assets, but it does not automatically recreate the original hierarchy, scripts, or project configuration.
- Any online login, payment, or server-dependent features need a legitimate backend and must not rely on another game's private credentials or services.
