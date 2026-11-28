# Fishing Frenzy asset reconstruction map

This map records names found in the extracted Unity AssetBundles. It is a reference for rebuilding the original presentation and behavior in Godot; it does not imply the original Unity scripts have been converted.

## Identified gameplay objects

- Fish-related objects: `Fish575_ShuZi02_0..9`, `Fish575_ShuZi_0..9`, `Fish_100000308`, `Fish_100000308_ice`, and `Fish_100000308_wuqi`.
- Cannon objects: `Cannon` and `Cannon_bg_1`.
- Cannon / weapon UI: `GunName`, `GunNum`, `GunPos`, `BgGun`, `MaxGun`, and `GunrateLevel`.
- Coin UI and effects: `CoinLabel`, `CoinRoot`, `UIPersonalShowCoinAdd`, `FX_CoinAddContainer`, `TextCoinAdd`, and `TextFinalCoin`.
- Fish kill / score UI: `UIKillFishRecord`, `MaxKillFish`, `Score_root`, and `Score`.
- Player UI: `PlayerName` and `UIChoosePlayerHead`.
- Battle UI: `UIItem_battle_emoji` and `battleEmojiScrollView`.

## Recovered prefab hierarchy

The extraction also recovered 3,038 Transform/RectTransform records and 3,038 GameObject-to-component links. Useful prefab roots include:

- HUD / player-related bundle: `BgGun`, `UIPersonalMain`, `BgInfomation`, `BgShenShou`, `BgShenJiang`, and `BgGodWar`.
- Score and battle UI bundle: `UIKillFishRecord`, `UIPersonalShowCoinAdd`, `UIChoosePlayerHead`, and `UIItem_battle_emoji`.
- Player profile / collection bundle: `Personal`, `KillFishRecord`, `UICollect`, `UICollectPopup`, and `ZhuangBan`.
- 3D fish prefab root: `Fish308`, containing fish, weapon/ice variants, bones, and animation-related objects.

Use `assets/original/unity_hierarchy_inventory.csv` and `assets/original/unity_component_links.csv` to trace parent-child transforms and component references.

## Identified Unity component types

The bundle inventory includes standard Unity UI components (`Image`, `Text`, `Button`, `ScrollRect`, `Toggle`, layout groups) and project components such as:

- `LanguageText`, `LanguageImage`
- `ButtonScaleEffect`
- `TweenPopWindow`, `TweenRotation`, `TweenScale`
- `Gradient2`, `TextGradient`
- `LoopScrollCtrl`, `LoopVerticalScrollRect`
- `ClippableParticle`, `HotFixClippableParticle`
- `XFishInfo`, `AttackEventClip`, `AttackEventTrack`

## Godot migration notes

1. Use `assets/original/asset_index.csv` to map extracted image, model, and audio files back to their Unity bundle and object identifiers.
2. Use `assets/original/unity_script_inventory.csv` to inspect Unity script class names and MonoBehaviour references.
3. Rebuild the UI with Godot `Control`, `TextureRect`, `Button`, `ScrollContainer`, and theme resources.
4. Reimplement fish movement, cannon aiming, hit detection, rewards, coin changes, and room behavior in GDScript.
5. Recreate missing materials and animation links after the model-to-texture relationships are identified.

## Important limitation

The source game is a compiled Unity/IL2CPP application with hot-update assemblies. Extracted AssetBundles provide art, model data, UI objects, and component references, but they do not provide a complete editable Unity project or directly convertible GDScript. The original game flow must be reconstructed and tested in Godot.
