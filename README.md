# Fishing Frenzy — Godot 4 reconstruction

This branch reconstructs selected parts of the supplied **Fishing Frenzy: Sea World** Unity game data in Godot 4. The original APK is compiled Unity/IL2CPP; its gameplay code cannot simply be converted into GDScript. Original assets and UI hierarchies are being inspected and rebuilt.

## Current progress

- Original archive from Release `Vroyal` is downloaded and checksum-verified by GitHub Actions.
- 75 Unity bundles scanned; 13,677 Unity objects inventoried with zero extraction errors.
- Imported into `assets/original/`:
  - 604 Sprite images and 533 Texture2D images converted to WebP.
  - 32 static Mesh OBJ exports.
  - 10 SkinnedMeshRenderer OBJ geometry exports, including the original `Fish_100000308` model.
  - 3 extracted WAV audio samples.
  - Unity object, transform hierarchy, component, UI, sprite, and renderer inventories.
- `scenes/original_fish_arena.tscn` is the current playable offline gameplay prototype, with fish HP, player cannon, coins/rewards, hit effects, and a bot opponent. It is a reconstruction prototype, not the original game's complete BattleStage.
- `scenes/asset_gallery.tscn` browses the extracted original sprite assets.
- `scenes/fish_308_preview.tscn` previews the extracted Fish308 mesh and base-color texture.
- `scenes/original_battle_ui_prefabs.tscn` contains reconstructed fragments of original Unity battle UI hierarchy. It is not yet a complete playable BattleStage.
- `scenes/original_gun_panel_preview.tscn` previews a reconstructed cannon panel.

## Open in Godot

Open the folder containing `project.godot` in Godot 4. The configured main scene is `scenes/original_fish_arena.tscn`.

Other inspection scenes can be opened manually:
- `scenes/asset_gallery.tscn`
- `scenes/fish_308_preview.tscn`
- `scenes/original_battle_ui_prefabs.tscn`
- `scenes/original_gun_panel_preview.tscn`

## Remaining reconstruction work

1. Rebuild the original lobby/HallStage hierarchy and visuals.
2. Reconstruct the complete BattleStage background, HUD, cannon, projectiles, fish spawning/paths, hit effects, and menus.
3. Restore fish rigging, materials, and animation; exported OBJ geometry is static and does not preserve the original 114-bone animation rig.
4. Continue rebuilding gameplay behavior in GDScript, including fish HP/rewards, bots, room flow, and offline play.
5. Validate touch controls and performance on Android before considering multiplayer.

## Asset visibility

This GitHub repository is currently public. Extracted game art and audio are therefore publicly visible. Keep the repository private unless you have the rights or permission to redistribute those original assets.
