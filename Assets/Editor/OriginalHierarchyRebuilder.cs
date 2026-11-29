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
        if (!File.Exists(hierarchyPath) || !File.Exists(componentPath))
        {
            EditorUtility.DisplayDialog("Original hierarchy data missing",
                "Import the generated Fishing Frenzy Unity project ZIP first. SourceData CSV inventories were not found.", "OK");
            return;
        }

        var names = ReadNames(componentPath);
        var rowsByBundle = ReadHierarchy(hierarchyPath);
        Directory.CreateDirectory(output);
        int built = 0;
        foreach (var pair in rowsByBundle)
        {
            var rows = pair.Value;
            var objects = new Dictionary<string, GameObject>();
            var transformIds = new Dictionary<string, TransformRow>();
            foreach (var row in rows)
            {
                if (string.IsNullOrEmpty(row.transformId) || string.IsNullOrEmpty(row.gameObjectId))
                    continue;
                if (objects.ContainsKey(row.transformId))
                    continue;

                string objectName;
                if (!names.TryGetValue(pair.Key + "|" + row.gameObjectId, out objectName))
                    objectName = row.type + "_" + row.transformId;

                GameObject go = new GameObject(objectName);
                if (row.type == "RectTransform")
                {
                    // Replace default Transform with RectTransform before scene hierarchy is assembled.
                    UnityEngine.Object.DestroyImmediate(go.transform);
                    var rect = go.AddComponent<RectTransform>();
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

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            foreach (var row in rows)
            {
                GameObject go;
                if (objects.TryGetValue(row.transformId, out go) && go.transform.parent == null)
                    SceneManager.MoveGameObjectToScene(go, scene);
            }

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
