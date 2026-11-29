# Fishing Frenzy — Godot 4 reconstruction

This branch is a reconstruction of the supplied **Fishing Frenzy: Sea World** Unity game data. The original APK is compiled Unity/IL2CPP, so its gameplay code cannot be directly converted into GDScript. Original assets and UI hierarchies are being extracted and rebuilt in Godot.

## Current progress

- Original archive from Release `Vroyal` is downloaded and checksum-verified by GitHub Actions.
- 75 Unity bundles scanned; 13,677 Unity objects inventoried with zero extraction errors.
- Imported into `assets/original/`:
  - 604 Sprite images and 533 Texture2D images converted to WebP.
  - 32 static Mesh OBJ exports.
  - 10 SkinnedMeshRenderer OBJ geometry exports, including the original `Fish_100000308` model.
  - 3 extracted WAV audio samples.
  - Unity object, transform hierarchy, component, UI, sprite, and renderer inventories.
- Added `scenes/asset_gallery.tscn` to browse original sprite assets on Android.
- Added `scenes/fish_308_preview.tscn` to inspect the extracted Fish308 mesh and base-color texture.
- Added `scenes/original_battle_ui_prefabs.tscn`, generated from original Unity UI hierarchy and component data in the battle-related asset bundle. It contains extracted UI prefab fragments (including fish-catch records, emoji UI, and related panels); it is **not yet the complete playable BattleStage**.
- The old `scenes/original_fish_arena.tscn` remains only as a clearly separate gameplay prototype. It is not the original game.

## Open on Android

Open this folder (the one containing `project.godot`) in Godot 4.

- The project opens the original sprite asset gallery by default.
- Original battle-related UI prefab reconstruction: `scenes/original_battle_ui_prefabs.tscn`.
- Fish308 3D asset preview: `scenes/fish_308_preview.tscn`.
- Optional gameplay prototype (not original gameplay): `scenes/original_fish_arena.tscn`.

## Remaining reconstruction work

1. Identify and rebuild the original lobby/HallStage hierarchy and visuals.
2. Reconstruct the complete BattleStage background, HUD, cannon, projectiles, fish spawning/paths, hit effects, and menus.
3. Restore fish rigging, materials, and animation; the exported OBJ geometry is static and does not preserve the original 114-bone animation rig.
4. Recover gameplay behavior from the available metadata and rebuild it in GDScript, including fish HP/rewards, bots, room flow, and offline play.
5. Validate touch controls and performance on Android before considering multiplayer.

## Asset visibility

This GitHub repository is currently public. The extracted game art and audio are therefore publicly visible. Keep the repository private unless you have the rights or permission to redistribute those original assets.
