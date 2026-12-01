# Fish308 rig hierarchy importer

This Unity Editor utility reconstructs the named Fish308 Transform tree from the
original extracted hierarchy metadata, including local position, quaternion
rotation, and local scale. It also adds Animator components to the two original
Animator root transforms and saves a prefab at
`Assets/Prefabs/Fish308_Rig_Hierarchy.prefab`.

1. Download and extract the `fishing-frenzy-animation-analysis` workflow artifact.
2. In Unity, open **Fishing Frenzy → Build Fish308 Rig Hierarchy**.
3. Select `Fish308Rig/rig_hierarchy.json`.

This step creates the bone hierarchy only. It does not yet attach skinned
meshes, restore materials, recreate the original Animator Controller, or
implement fishing gameplay. Use the separate Fish308 animation importer for
the decoded Transform animation clips.
