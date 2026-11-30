using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using UnityEngine.EventSystems;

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
        if (string.IsNullOrEmpty(value)) return Color.white;

        // UnityPy exports colors as either "r,g,b,a" or
        // "ColorRGBA(r=..., g=..., b=..., a=...)". Strip labels and wrapper
        // before parsing so recovered UI graphics do not become transparent black.
        int open = value.IndexOf('(');
        int close = value.LastIndexOf(')');
        if (open >= 0 && close > open)
            value = value.Substring(open + 1, close - open - 1);

        var parts = value.Split(',');
        if (parts.Length < 4) return Color.white;

        float[] channels = new float[4];
        for (int i = 0; i < 4; i++)
        {
            string channel = parts[i].Trim();
            int equals = channel.LastIndexOf('=');
            if (equals >= 0) channel = channel.Substring(equals + 1).Trim();
            float parsed;
            if (!float.TryParse(channel, NumberStyles.Float, CultureInfo.InvariantCulture, out parsed))
                return Color.white;
            channels[i] = Mathf.Clamp01(parsed);
        }
        return new Color(channels[0], channels[1], channels[2], channels[3]);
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
    private sealed class UiRow
    {
        public string bundle, className, componentId, gameObjectId, targetGraphicId, spriteFile, text, imageType;
        public int fontSize;
        public bool enabled, raycastTarget, interactable;
        public Color color;
    }

    private static Dictionary<string, string> ReadScriptClasses(string path)
    {
        var result = new Dictionary<string, string>();
        if (!File.Exists(path)) return result;
        foreach (var f in ReadCsv(path))
        {
            if (f.Count < 7 || f[0] == "bundle" || string.IsNullOrEmpty(f[3])) continue;
            result[f[0] + "|" + f[1]] = f[3];
        }
        return result;
    }

    private static Dictionary<string, List<UiRow>> ReadUiComponents(string uiPath, string scriptPath)
    {
        var result = new Dictionary<string, List<UiRow>>();
        var classes = ReadScriptClasses(scriptPath);
        if (!File.Exists(uiPath)) return result;
        foreach (var f in ReadCsv(uiPath))
        {
            if (f.Count < 17 || f[0] == "bundle") continue;
            string className;
            if (!classes.TryGetValue(f[0] + "|" + f[3], out className)) continue;
            if (className != "Image" && className != "Text" && className != "Button" &&
                className != "Toggle" && className != "ScrollRect" && className != "Mask" &&
                className != "RectMask2D" && className != "Shadow" && className != "Outline" &&
                className != "VerticalLayoutGroup" && className != "HorizontalLayoutGroup" &&
                className != "GridLayoutGroup" && className != "ContentSizeFitter" &&
                className != "LayoutElement" && className != "AspectRatioFitter") continue;
            var row = new UiRow {
                bundle = f[0], className = className, componentId = f[1],
                gameObjectId = f[4], targetGraphicId = f[9], spriteFile = f[6],
                text = f[10], fontSize = ParseInt(f[11]), color = ParseColor(f[12]), imageType = f[13],
                raycastTarget = f[14] != "0" && !string.Equals(f[14], "false", StringComparison.OrdinalIgnoreCase),
                interactable = f[15] != "0" && !string.Equals(f[15], "false", StringComparison.OrdinalIgnoreCase),
                enabled = f[16] != "0" && !string.Equals(f[16], "false", StringComparison.OrdinalIgnoreCase)
            };
            List<UiRow> list;
            if (!result.TryGetValue(row.bundle, out list)) result[row.bundle] = list = new List<UiRow>();
            list.Add(row);
        }
        return result;
    }

    private static void RestoreUiComponents(string bundle, Dictionary<string, GameObject> objectsByGameObjectId,
        Dictionary<string, List<UiRow>> uiRows)
    {
        List<UiRow> rows;
        if (!uiRows.TryGetValue(bundle, out rows) || rows.Count == 0) return;
        var uiRoots = new HashSet<GameObject>();
        var gameObjectByComponentId = new Dictionary<string, GameObject>();
        var buttonRows = new List<UiRow>();
        foreach (var row in rows)
        {
            GameObject go;
            if (!objectsByGameObjectId.TryGetValue(row.gameObjectId, out go)) continue;
            if (!(go.transform is RectTransform)) continue;
            if (!string.IsNullOrEmpty(row.componentId))
                gameObjectByComponentId[row.componentId] = go;

            if (row.className == "Image")
            {
                var image = go.GetComponent<Image>();
                if (image == null) image = go.AddComponent<Image>();
                image.sprite = LoadOriginalSprite(row.spriteFile);
                image.color = row.color;
                int imageType = ParseInt(row.imageType);
                if (imageType >= 0 && imageType <= 3) image.type = (Image.Type)imageType;
                image.enabled = row.enabled;
                image.raycastTarget = row.raycastTarget;
            }
            else if (row.className == "Text")
            {
                var label = go.GetComponent<Text>();
                if (label == null) label = go.AddComponent<Text>();
                label.text = row.text ?? "";
                if (row.fontSize > 0) label.fontSize = row.fontSize;
                label.color = row.color;
                label.enabled = row.enabled;
                label.raycastTarget = row.raycastTarget;
                if (label.font == null)
                    label.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
            }
            else if (row.className == "Button")
            {
                var button = go.GetComponent<Button>();
                if (button == null) button = go.AddComponent<Button>();
                button.enabled = row.enabled;
                button.interactable = row.interactable;
                buttonRows.Add(row);
            }
            else if (row.className == "Toggle")
            {
                var toggle = go.GetComponent<Toggle>();
                if (toggle == null) toggle = go.AddComponent<Toggle>();
                toggle.enabled = row.enabled;
                toggle.interactable = row.interactable;
                toggle.graphic = FindFirstGraphicInChildren(go.transform, go.transform);
            }
            else if (row.className == "ScrollRect")
            {
                var scroll = go.GetComponent<ScrollRect>();
                if (scroll == null) scroll = go.AddComponent<ScrollRect>();
                scroll.enabled = row.enabled;
                scroll.horizontal = true;
                scroll.vertical = true;
                scroll.viewport = FindNamedRectChild(go.transform, "Viewport");
                scroll.content = FindNamedRectChild(go.transform, "Content");
            }
            else if (row.className == "Mask")
            {
                var mask = go.GetComponent<Mask>();
                if (mask == null) mask = go.AddComponent<Mask>();
                mask.enabled = row.enabled;
                mask.showMaskGraphic = true;
            }
            else if (row.className == "RectMask2D")
            {
                var mask = go.GetComponent<RectMask2D>();
                if (mask == null) mask = go.AddComponent<RectMask2D>();
                mask.enabled = row.enabled;
            }
            else if (row.className == "Shadow" || row.className == "Outline")
            {
                Shadow effect = row.className == "Outline"
                    ? (Shadow)(go.GetComponent<Outline>() ?? go.AddComponent<Outline>())
                    : (Shadow)(go.GetComponent<Shadow>() ?? go.AddComponent<Shadow>());
                effect.enabled = row.enabled;
                effect.effectColor = row.color;
            }
            else if (row.className == "VerticalLayoutGroup")
            {
                var layout = go.GetComponent<VerticalLayoutGroup>();
                if (layout == null) layout = go.AddComponent<VerticalLayoutGroup>();
                layout.enabled = row.enabled;
            }
            else if (row.className == "HorizontalLayoutGroup")
            {
                var layout = go.GetComponent<HorizontalLayoutGroup>();
                if (layout == null) layout = go.AddComponent<HorizontalLayoutGroup>();
                layout.enabled = row.enabled;
            }
            else if (row.className == "GridLayoutGroup")
            {
                var layout = go.GetComponent<GridLayoutGroup>();
                if (layout == null) layout = go.AddComponent<GridLayoutGroup>();
                layout.enabled = row.enabled;
            }
            else if (row.className == "ContentSizeFitter")
            {
                var fitter = go.GetComponent<ContentSizeFitter>();
                if (fitter == null) fitter = go.AddComponent<ContentSizeFitter>();
                fitter.enabled = row.enabled;
            }
            else if (row.className == "LayoutElement")
            {
                var layout = go.GetComponent<LayoutElement>();
                if (layout == null) layout = go.AddComponent<LayoutElement>();
                layout.enabled = row.enabled;
            }
            else if (row.className == "AspectRatioFitter")
            {
                var fitter = go.GetComponent<AspectRatioFitter>();
                if (fitter == null) fitter = go.AddComponent<AspectRatioFitter>();
                fitter.enabled = row.enabled;
            }

            Transform root = go.transform;
            while (root.parent != null) root = root.parent;
            if (root is RectTransform) uiRoots.Add(root.gameObject);
        }

        // Resolve Button.targetGraphic only after every Image component has been restored.
        foreach (var row in buttonRows)
        {
            GameObject buttonObject;
            GameObject graphicObject;
            if (!objectsByGameObjectId.TryGetValue(row.gameObjectId, out buttonObject)) continue;
            if (string.IsNullOrEmpty(row.targetGraphicId) ||
                !gameObjectByComponentId.TryGetValue(row.targetGraphicId, out graphicObject)) continue;
            var button = buttonObject.GetComponent<Button>();
            var graphic = graphicObject.GetComponent<Graphic>();
            if (button != null && graphic != null) button.targetGraphic = graphic;
        }
        if (uiRoots.Count == 0) return;
        var canvasObject = new GameObject("__ReconstructedCanvas", typeof(RectTransform), typeof(Canvas),
            typeof(CanvasScaler), typeof(GraphicRaycaster));
        var canvas = canvasObject.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        var scaler = canvasObject.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920f, 1080f);
        scaler.matchWidthOrHeight = 0.5f;
        foreach (var root in uiRoots) root.transform.SetParent(canvasObject.transform, false);

        // Recovered Buttons and Toggles need an EventSystem to receive pointer input
        // when these inspection scenes are opened in Play Mode.
        if (UnityEngine.Object.FindObjectOfType<EventSystem>() == null)
        {
            var eventSystemObject = new GameObject("EventSystem",
                typeof(EventSystem), typeof(StandaloneInputModule));
            eventSystemObject.transform.SetAsLastSibling();
        }
    }

    private static RectTransform FindNamedRectChild(Transform parent, string childName)
    {
        for (int i = 0; i < parent.childCount; i++)
        {
            Transform child = parent.GetChild(i);
            if (string.Equals(child.name, childName, StringComparison.OrdinalIgnoreCase))
                return child as RectTransform;
        }
        return null;
    }

    private static Graphic FindFirstGraphicInChildren(Transform root, Transform skipRoot)
    {
        for (int i = 0; i < root.childCount; i++)
        {
            Transform child = root.GetChild(i);
            Graphic graphic = child.GetComponent<Graphic>();
            if (graphic != null) return graphic;
            graphic = FindFirstGraphicInChildren(child, skipRoot);
            if (graphic != null) return graphic;
        }
        return null;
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
        var uiComponents = ReadUiComponents(data + "/unity_ui_component_inventory.csv", data + "/unity_script_inventory.csv");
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
            RestoreUiComponents(pair.Key, objectsByGameObjectId, uiComponents);

            string file = SafeFileName(Path.GetFileNameWithoutExtension(pair.Key)) + ".unity";
            string assetPath = output + "/" + file;
            EditorSceneManager.SaveScene(scene, assetPath);
            built++;
        }

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        EditorUtility.DisplayDialog("Hierarchy reconstruction complete",
            "Created " + built + " bundle hierarchy scenes under " + output +
            ". Restored available SpriteRenderer, mesh, UI Image and Text data. Original scripts, prefab links, materials, animations, and gameplay are still not recreated.", "OK");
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
