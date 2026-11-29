#if UNITY_EDITOR
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.SceneManagement;

public static class OriginalAssetGalleryBuilder
{
    private const string OutputFolder = "Assets/Scenes";
    private const string OutputScene = "Assets/Scenes/OriginalAssetGallery.unity";

    [MenuItem("Fishing Frenzy/Build Original Asset Gallery")]
    public static void Build()
    {
        EnsureFolder(OutputFolder);
        string[] roots = {
            "Assets/OriginalExtracted/Art/Sprites",
            "Assets/OriginalExtracted/Art/Textures",
            "Assets/OriginalExtracted/Art/ReferencedSprites"
        };

        int changed = 0;
        foreach (string root in roots)
        {
            if (!Directory.Exists(root)) continue;
            foreach (string file in Directory.GetFiles(root, "*.*", SearchOption.AllDirectories))
            {
                if (!file.EndsWith(".png", System.StringComparison.OrdinalIgnoreCase)) continue;
                var importer = AssetImporter.GetAtPath(file) as TextureImporter;
                if (importer == null || importer.textureType == TextureImporterType.Sprite) continue;
                importer.textureType = TextureImporterType.Sprite;
                importer.spriteImportMode = SpriteImportMode.Single;
                importer.mipmapEnabled = false;
                importer.SaveAndReimport();
                changed++;
            }
        }

        string[] spriteGuids = AssetDatabase.FindAssets("t:Sprite", roots);
        var sprites = spriteGuids
            .Select(g => AssetDatabase.GUIDToAssetPath(g))
            .Distinct()
            .OrderBy(p => Path.GetFileNameWithoutExtension(p))
            .ToArray();

        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
        var canvasObject = new GameObject("Original Asset Gallery", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
        var canvas = canvasObject.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        var scaler = canvasObject.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920, 1080);
        scaler.matchWidthOrHeight = 0.5f;

        var panel = CreateUI("Panel", canvasObject.transform);
        Stretch(panel.GetComponent<RectTransform>());
        var panelImage = panel.AddComponent<Image>();
        panelImage.color = new Color(0.055f, 0.07f, 0.11f, 1f);

        var title = CreateUI("Title", panel.transform);
        var titleRect = title.GetComponent<RectTransform>();
        titleRect.anchorMin = new Vector2(0, 1);
        titleRect.anchorMax = new Vector2(1, 1);
        titleRect.pivot = new Vector2(0.5f, 1);
        titleRect.anchoredPosition = new Vector2(0, -24);
        titleRect.sizeDelta = new Vector2(-48, 70);
        var titleText = title.AddComponent<Text>();
        titleText.text = "FISHING FRENZY — ORIGINAL ASSETS (" + sprites.Length + ")";
        titleText.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
        titleText.fontSize = 34;
        titleText.fontStyle = FontStyle.Bold;
        titleText.color = Color.white;
        titleText.alignment = TextAnchor.MiddleCenter;

        var scrollObject = CreateUI("Scroll View", panel.transform);
        var scrollRectTransform = scrollObject.GetComponent<RectTransform>();
        scrollRectTransform.anchorMin = Vector2.zero;
        scrollRectTransform.anchorMax = Vector2.one;
        scrollRectTransform.offsetMin = new Vector2(24, 24);
        scrollRectTransform.offsetMax = new Vector2(-24, -112);
        var scroll = scrollObject.AddComponent<ScrollRect>();
        scroll.horizontal = false;
        scroll.vertical = true;
        scroll.movementType = ScrollRect.MovementType.Clamped;

        var viewport = CreateUI("Viewport", scrollObject.transform);
        var viewportRect = viewport.GetComponent<RectTransform>();
        Stretch(viewportRect);
        viewport.AddComponent<RectMask2D>();
        scroll.viewport = viewportRect;

        var content = CreateUI("Content", viewport.transform);
        var contentRect = content.GetComponent<RectTransform>();
        contentRect.anchorMin = new Vector2(0, 1);
        contentRect.anchorMax = new Vector2(1, 1);
        contentRect.pivot = new Vector2(0.5f, 1);
        contentRect.anchoredPosition = Vector2.zero;
        var grid = content.AddComponent<GridLayoutGroup>();
        grid.cellSize = new Vector2(190, 190);
        grid.spacing = new Vector2(16, 16);
        grid.padding = new RectOffset(12, 12, 12, 12);
        grid.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
        grid.constraintCount = 6;
        var fitter = content.AddComponent<ContentSizeFitter>();
        fitter.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
        scroll.content = contentRect;

        foreach (string path in sprites)
        {
            Sprite sprite = AssetDatabase.LoadAssetAtPath<Sprite>(path);
            if (sprite == null) continue;
            var card = CreateUI(Path.GetFileNameWithoutExtension(path), content.transform);
            var image = card.AddComponent<Image>();
            image.sprite = sprite;
            image.preserveAspect = true;
            var labelObject = CreateUI("Name", card.transform);
            var labelRect = labelObject.GetComponent<RectTransform>();
            labelRect.anchorMin = new Vector2(0, 0);
            labelRect.anchorMax = new Vector2(1, 0);
            labelRect.pivot = new Vector2(0.5f, 0);
            labelRect.sizeDelta = new Vector2(0, 38);
            var label = labelObject.AddComponent<Text>();
            label.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
            label.fontSize = 13;
            label.color = Color.white;
            label.alignment = TextAnchor.MiddleCenter;
            label.horizontalOverflow = HorizontalWrapMode.Wrap;
            label.text = Path.GetFileNameWithoutExtension(path);
        }

        EditorSceneManager.SaveScene(scene, OutputScene);
        AssetDatabase.SaveAssets();
        Debug.Log("Built original asset gallery with " + sprites.Length + " sprites. Reimported " + changed + " PNG textures as sprites. Scene: " + OutputScene);
    }

    private static GameObject CreateUI(string name, Transform parent)
    {
        var go = new GameObject(name, typeof(RectTransform));
        go.transform.SetParent(parent, false);
        return go;
    }

    private static void Stretch(RectTransform rect)
    {
        rect.anchorMin = Vector2.zero;
        rect.anchorMax = Vector2.one;
        rect.offsetMin = Vector2.zero;
        rect.offsetMax = Vector2.zero;
    }

    private static void EnsureFolder(string path)
    {
        if (AssetDatabase.IsValidFolder(path)) return;
        string parent = Path.GetDirectoryName(path).Replace("\\", "/");
        string folder = Path.GetFileName(path);
        if (!AssetDatabase.IsValidFolder(parent)) EnsureFolder(parent);
        AssetDatabase.CreateFolder(parent, folder);
    }
}
#endif
