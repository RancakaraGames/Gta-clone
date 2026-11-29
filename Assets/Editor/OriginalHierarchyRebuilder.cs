using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

/// <summary>
/// Rebuilds serialized Transform/RectTransform trees from extracted Unity bundle inventories.
/// These are hierarchy reconstructions only; they do not recreate original scripts or gameplay.
/// </summary>
public static class OriginalHierarchyRebuilder
{

    private sealed class RendererRow
    {
        public string bundle, type, gameObjectId, spriteFile, meshPathId;
        public int sortingOrder;
        public bool enabled, flipX, flipY;
        public Color color;
    }

    private static Dictionary<string, List<RendererRow>> ReadSpriteRenderers(string path)
    {
        var result = new Dictionary<string, List<RendererRow>>();
        if (!File.Exists(path)) return result;
        foreach (var f in ReadCsv(path))
        {
            if (f.Count < 16 || f[0] == "bundle") continue;
            if (f[1] != "SpriteRenderer" && f[1] != "MeshFilter" && f[1] != "MeshRenderer") continue;
            var row = new RendererRow {
                bundle = f[0], type = f[1], gameObjectId = f[4], meshPathId = f[6],
                enabled = f[10] != "0" && !string.Equals(f[10], "false", StringComparison.OrdinalIgnoreCase),
                sortingOrder = ParseInt(f[11]), flipX = f[12] == "1" || f[12].ToLowerInvariant() == "true",
                flipY = f[13] == "1" || f[13].ToLowerInvariant() == "true",
                color = ParseColor(f[14]), spriteFile = f[15]
            };
            List<RendererRow> list;
            if (!result.TryGetValue(row.bundle, out list))
                result[row.bundle] = list = new List<RendererRow>();
            list.Add(row);
        }
        return result;
    }

    private static int ParseInt(string value)
    {
        int parsed;
        return int.TryParse(value, NumberStyles.Integer, CultureInfo.InvariantCulture, out parsed) ? parsed : 0;
    }

    private static Color ParseColor(string value)
    {
        var p = value.Split(',');
        if (p.Length < 4) return Color.white;
        return new Color(ParseFloat(p[0]), ParseFloat(p[1]), ParseFloat(p[2]), ParseFloat(p[3]));
    }

    private static Sprite LoadOriginalSprite(string exportedFile)
    {
        if (string.IsNullOrEmpty(exportedFile)) return null;
        string fileName = Path.GetFileName(exportedFile);
        string[] guids = AssetDatabase.FindAssets(Path.GetFileNameWithoutExtension(fileName) + " t:Texture2D",
            new[] { "Assets/OriginalExtracted/Art/ReferencedSprites" });
        foreach (string guid in guids)
        {
            string assetPath = AssetDatabase.GUIDToAssetPath(guid);
            if (!string.Equals(Path.GetFileName(assetPath), fileName, StringComparison.OrdinalIgnoreCase))
                continue;
            var importer = AssetImporter.GetAtPath(assetPath) as TextureImporter;
            if (importer != null && importer.textureType != TextureImporterType.Sprite)
            {
                importer.textureType = TextureImporterType.Sprite;
                importer.spriteImportMode = SpriteImportMode.Single;
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Sprite>(assetPath);
        }
        return null;
    }

    private static void RestoreSpriteRenderers(string bundle, Dictionary<string, GameObject> objectsByGameObjectId,
        Dictionary<string, List<RendererRow>> rendererRows)
    {
        List<RendererRow> rows;
        if (!rendererRows.TryGetValue(bundle, out rows)) return;
        foreach (var row in rows)
        {
            GameObject go;
            if (!objectsByGameObjectId.TryGetValue(row.gameObjectId, out go)) continue;
            Sprite sprite = LoadOriginalSprite(row.spriteFile);
            if (sprite == null) continue;
            var renderer = go.GetComponent<SpriteRenderer>();
            if (renderer == null) renderer = go.AddComponent<SpriteRenderer>();
            renderer.sprite = sprite;
            renderer.enabled = row.enabled;
            renderer.sortingOrder = row.sortingOrder;
            renderer.flipX = row.flipX;
            renderer.flipY = row.flipY;
            renderer.color = row.color;
        }
    }

    private static Dictionary<string, string> ReadMeshFiles(string path)
    {
        var result = new Dictionary<string, string>();
        if (!File.Exists(path)) return result;
        foreach (var f in ReadCsv(path))
        {
            if (f.Count < 5 || f[0] == "bundle" || f[1] != "Mesh") continue;
            result[f[0] + "|" + f[2]] = f[4];
        }
        return result;
    }

    private static Mesh LoadOriginalMesh(string exportedFile)
    {
        if (string.IsNullOrEmpty(exportedFile)) return null;
        string fileName = Path.GetFileName(exportedFile);
        string[] guids = AssetDatabase.FindAssets(Path.GetFileNameWithoutExtension(fileName) + " t:Model",
            new[] { "Assets/OriginalExtracted/Models/Meshes" });
        foreach (string guid in guids)
        {
            string assetPath = AssetDatabase.GUIDToAssetPath(guid);
            if (!string.Equals(Path.GetFileName(assetPath), fileName, StringComparison.OrdinalIgnoreCase)) continue;
            foreach (UnityEngine.Object asset in AssetDatabase.LoadAllAssetsAtPath(assetPath))
            {
                Mesh mesh = asset as Mesh;
                if (mesh != null) return mesh;
            }
        }
        return null;
    }

    private static void RestoreMeshComponents(string bundle, Dictionary<string, GameObject> objectsByGameObjectId,
        Dictionary<string, List<RendererRow>> rendererRows, Dictionary<string, string> meshFiles)
    {
        List<RendererRow> rows;
        if (!rendererRows.TryGetValue(bundle, out rows)) return;
        foreach (var row in rows)
        {
            GameObject go;
            if (!objectsByGameObjectId.TryGetValue(row.gameObjectId, out go)) continue;
            if (row.type == "MeshFilter")
            {
                string exportedFile;
                if (!meshFiles.TryGetValue(bundle + "|" + row.meshPathId, out exportedFile)) continue;
                Mesh mesh = LoadOriginalMesh(exportedFile);
                if (mesh == null) continue;
                var filter = go.GetComponent<MeshFilter>();
                if (filter == null) filter = go.AddComponent<MeshFilter>();
                filter.sharedMesh = mesh;
            }
            else if (row.type == "MeshRenderer")
            {
                var renderer = go.GetComponent<MeshRenderer>();
                if (renderer == null) renderer = go.AddComponent<MeshRenderer>();
                renderer.enabled = row.enabled;
                renderer.sortingOrder = row.sortingOrder;
            }
        }
    }
    private sealed class TransformRow
    {
        public string bundle, type, transformId, gameObjectId, parentId;
        public Vector3 localPosition, localScale;
        public Vector2 anchoredPosition, sizeDelta, anchorMin, anchorMax, pivot;
    }

    [MenuItem("Fishing Frenzy/Rebuild Serialized Hierarchy Scenes")]
    public static void BuildScenes()
    {
        const string data = "Assets/OriginalExtracted/SourceData";
        const string output = "Assets/Reconstructed/SerializedHierarchies";
        string hierarchyPath = data + "/unity_hierarchy_inventory.csv";
        string componentPath = data + "/unity_component_links.csv";
        string rendererPath = data + "/unity_renderer_inventory.csv";
        if (!File.Exists(hierarchyPath) || !File.Exists(componentPath))
        {
            EditorUtility.DisplayDialog("Original hierarchy data missing",
                "Import the generated Fishing Frenzy Unity project ZIP first. SourceData CSV inventories were not found.", "OK");
            return;
        }

        var names = ReadNames(componentPath);
        var rowsByBundle = ReadHierarchy(hierarchyPath);
        var spriteRenderers = ReadSpriteRenderers(rendererPath);
        var meshFiles = ReadMeshFiles(data + "/unity_object_inventory.csv");
        Directory.CreateDirectory(output);
        int built = 0;
        foreach (var pair in rowsByBundle)
        {
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var rows = pair.Value;
            var objects = new Dictionary<string, GameObject>();
            var transformIds = new Dictionary<string, TransformRow>();
            var objectsByGameObjectId = new Dictionary<string, GameObject>();
            foreach (var row in rows)
            {
                if (string.IsNullOrEmpty(row.transformId) || string.IsNullOrEmpty(row.gameObjectId))
                    continue;
                if (objects.ContainsKey(row.transformId))
                    continue;

                string objectName;
                if (!names.TryGetValue(pair.Key + "|" + row.gameObjectId, out objectName))
                    objectName = row.type + "_" + row.transformId;

                GameObject go = row.type == "RectTransform"
                    ? new GameObject(objectName, typeof(RectTransform))
                    : new GameObject(objectName);
                if (row.type == "RectTransform")
                {
                    var rect = (RectTransform)go.transform;
                    rect.localPosition = row.localPosition;
                    rect.localScale = row.localScale;
                    rect.anchoredPosition = row.anchoredPosition;
                    rect.sizeDelta = row.sizeDelta;
                    rect.anchorMin = row.anchorMin;
                    rect.anchorMax = row.anchorMax;
                    rect.pivot = row.pivot;
                }
                else
                {
                    go.transform.localPosition = row.localPosition;
                    go.transform.localScale = row.localScale;
                }
                objects[row.transformId] = go;
                transformIds[row.transformId] = row;
                objectsByGameObjectId[row.gameObjectId] = go;
            }

            foreach (var row in rows)
            {
                GameObject child;
                if (!objects.TryGetValue(row.transformId, out child))
                    continue;
                GameObject parent;
                if (!string.IsNullOrEmpty(row.parentId) && objects.TryGetValue(row.parentId, out parent))
                    child.transform.SetParent(parent.transform, false);
            }

            RestoreSpriteRenderers(pair.Key, objectsByGameObjectId, spriteRenderers);
            RestoreMeshComponents(pair.Key, objectsByGameObjectId, spriteRenderers, meshFiles);

            string file = SafeFileName(Path.GetFileNameWithoutExtension(pair.Key)) + ".unity";
            string assetPath = output + "/" + file;
            EditorSceneManager.SaveScene(scene, assetPath);
            built++;
        }

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        EditorUtility.DisplayDialog("Hierarchy reconstruction complete",
            "Created " + built + " bundle hierarchy scenes under " + output +
            ". These preserve serialized object names and transform/layout values where available, but not original scripts, prefab links, materials, animations, or gameplay.", "OK");
    }

    private static Dictionary<string, string> ReadNames(string path)
    {
        var result = new Dictionary<string, string>();
        foreach (var fields in ReadCsv(path))
        {
            if (fields.Count < 4 || fields[0] == "bundle") continue;
            result[fields[0] + "|" + fields[1]] = fields[2];
        }
        return result;
    }

    private static Dictionary<string, List<TransformRow>> ReadHierarchy(string path)
    {
        var result = new Dictionary<string, List<TransformRow>>();
        foreach (var f in ReadCsv(path))
        {
            if (f.Count < 13 || f[0] == "bundle") continue;
            var row = new TransformRow {
                bundle = f[0], type = f[1], transformId = f[2], gameObjectId = f[3], parentId = f[4],
                localPosition = ParseV3(f[6]), localScale = ParseV3(f[7], Vector3.one),
                anchoredPosition = ParseV2(f[8]), sizeDelta = ParseV2(f[9]),
                anchorMin = ParseV2(f[10]), anchorMax = ParseV2(f[11]), pivot = ParseV2(f[12], new Vector2(.5f,.5f))
            };
            List<TransformRow> list;
            if (!result.TryGetValue(row.bundle, out list))
                result[row.bundle] = list = new List<TransformRow>();
            list.Add(row);
        }
        return result;
    }

    private static Vector3 ParseV3(string value, Vector3 fallback = default(Vector3))
    {
        var p = value.Split(',');
        if (p.Length < 3) return fallback;
        return new Vector3(ParseFloat(p[0]), ParseFloat(p[1]), ParseFloat(p[2]));
    }

    private static Vector2 ParseV2(string value, Vector2 fallback = default(Vector2))
    {
        var p = value.Split(',');
        if (p.Length < 2) return fallback;
        return new Vector2(ParseFloat(p[0]), ParseFloat(p[1]));
    }

    private static float ParseFloat(string value)
    {
        float parsed;
        return float.TryParse(value, NumberStyles.Float, CultureInfo.InvariantCulture, out parsed) ? parsed : 0f;
    }

    // Small RFC-4180-compatible CSV reader for quoted commas and escaped quotes.
    private static IEnumerable<List<string>> ReadCsv(string path)
    {
        using (var reader = new StreamReader(path))
        {
            string line;
            while ((line = reader.ReadLine()) != null)
            {
                var fields = new List<string>();
                var current = "";
                bool quoted = false;
                for (int i = 0; i < line.Length; i++)
                {
                    char c = line[i];
                    if (c == '"')
                    {
                        if (quoted && i + 1 < line.Length && line[i + 1] == '"')
                        {
                            current += '"'; i++;
                        }
                        else quoted = !quoted;
                    }
                    else if (c == ',' && !quoted)
                    {
                        fields.Add(current); current = "";
                    }
                    else current += c;
                }
                fields.Add(current);
                yield return fields;
            }
        }
    }

    private static string SafeFileName(string value)
    {
        foreach (char c in Path.GetInvalidFileNameChars())
            value = value.Replace(c, '_');
        return value;
    }
}
