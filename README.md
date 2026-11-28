# Fishing Frenzy — Godot 4 reconstruction

This branch is the Godot project for rebuilding the supplied Fishing Frenzy: Sea World game. It is not a new Unity project and does not contain a direct conversion of the original compiled Unity code.

## Current progress

- Godot 4 project foundation and a playable touch/mouse prototype.
- Original Unity AssetBundles downloaded and checked against the Release archive checksum.
- 75 Unity bundles scanned; 13,677 Unity objects inventoried with no extraction errors in the successful extraction run.
- Imported into `assets/original/`:
  - 604 Sprite images converted to WebP.
  - 533 Texture2D images converted to WebP.
  - 32 Mesh exports in OBJ format.
  - 3 extracted WAV audio samples.
  - Asset mapping CSV and Unity script/component inventory.
- Added `scenes/fish_model_preview.tscn` as a separate scene to inspect an extracted fish mesh.

## Open on Android

Open the folder containing `project.godot` in Godot 4. To inspect the extracted fish model, open `scenes/fish_model_preview.tscn`.

## Remaining reconstruction work

1. Identify and map the original textures/materials to the exported meshes.
2. Rebuild the original lobby, room selection, HUD, cannon, fish movement, hit effects, and menus using the extracted art.
3. Reimplement the gameplay and virtual coin logic in GDScript; compiled Unity/IL2CPP code is not directly convertible.
4. Add bot opponents and test offline play before implementing multiplayer.

## Asset visibility

This GitHub repository is currently public. The extracted art and audio are therefore publicly visible. Keep the repository private unless you have the rights or permission to redistribute those original game assets.
