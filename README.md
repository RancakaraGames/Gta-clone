# Fishing Frenzy — Godot 4 reconstruction

This branch rebuilds the supplied Fishing Frenzy: Sea World game from the original Unity game-data archive. The compiled Unity/IL2CPP source code is not directly convertible to GDScript, so gameplay and scenes must be reconstructed.

## Current progress

- Godot 4 foundation and a touch/mouse gameplay prototype.
- Original archive downloaded from Release `Vroyal` and checksum-verified.
- 75 Unity bundles scanned; 13,677 Unity objects inventoried with zero extraction errors.
- Imported into `assets/original/`:
  - 604 Sprite images and 533 Texture2D images converted to WebP.
  - 32 static Mesh OBJ exports.
  - 10 SkinnedMeshRenderer OBJ geometry exports, including the original `Fish_100000308` model.
  - 3 extracted WAV audio samples.
  - Unity object, transform hierarchy, component, UI, and sprite-to-file inventories.
- Added `scenes/asset_gallery.tscn` to browse the original sprite library on Android.
- Added `scenes/fish_308_preview.tscn` to inspect the extracted Fish308 mesh with its original base-color texture.
- Added `scenes/original_fish_arena.tscn`, a touch-playable arena using eight named fish sprites from the extracted Unity catalog, with reconstructed projectile hits, fish catches, score, coin rewards, and hit effects.

## Open on Android

Open the folder containing `project.godot` in Godot 4.

- Main touch prototype: run the project normally.
- Original sprite browser: open `scenes/asset_gallery.tscn`.
- Fish308 3D preview: open `scenes/fish_308_preview.tscn`.
- Original fish arena preview: open `scenes/original_fish_arena.tscn`; it loads eight named fish sprites from the extracted catalog and supports touch aiming/firing, hit detection, 100-coin shot costs, and fish rewards.

The exported OBJ preview contains static mesh geometry only; the original 114-bone rig and animation clips still need to be rebuilt/imported for proper swimming animation.

## Remaining reconstruction work

1. Restore fish rigging, materials, and animation from the original Unity hierarchy.
2. Rebuild the original fishing room, background, HUD, cannon, projectile, fish paths, hit effects, and menus.
3. Rebuild fish HP/individual reward balance, bot players, and offline match flow in GDScript; the arena preview currently has simple one-hit fish and provisional rewards.
4. Validate touch controls and performance on Android before adding multiplayer.

## Asset visibility

This GitHub repository is currently public. The extracted game art and audio are therefore publicly visible. Keep the repository private unless you have the rights or permission to redistribute those original assets.
