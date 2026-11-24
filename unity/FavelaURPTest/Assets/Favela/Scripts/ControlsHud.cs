using UnityEngine;

namespace Favela
{
    /// <summary>On-screen control instructions (IMGUI, no package needed) and the door interaction prompt. Edit the text below to change it.</summary>
    public class ControlsHud : MonoBehaviour
    {
        public PlayableController controller;

        public const string Instructions =
            "WASD   move\n" +
            "Mouse  look around\n" +
            "Shift  run\n" +
            "E      open / close door (when the prompt shows)\n" +
            "Esc    release mouse  -  click to capture it again";

        /// <summary>Number of IMGUI repaints drawn so far (lets a test prove OnGUI actually runs).</summary>
        public int DrawCount { get; private set; }

        GUIStyle label, prompt;
        Texture2D shade;

        void OnGUI()
        {
            if (Event.current.type == EventType.Repaint) DrawCount++;
            if (label == null)
            {
                label = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.UpperLeft, richText = false };
                label.normal.textColor = Color.white;
                prompt = new GUIStyle(label) { alignment = TextAnchor.MiddleCenter, fontStyle = FontStyle.Bold };
                shade = new Texture2D(1, 1);
                shade.SetPixel(0, 0, new Color(0f, 0f, 0f, 0.55f));
                shade.Apply();
            }
            int size = Mathf.Max(12, Screen.height / 45);
            label.fontSize = size;
            prompt.fontSize = Mathf.RoundToInt(size * 1.5f);

            float w = size * 27f, h = size * 7.2f;
            GUI.DrawTexture(new Rect(12, 12, w, h), shade);
            GUI.Label(new Rect(24, 18, w - 24, h - 12), Instructions, label);

            string text = controller != null ? controller.Prompt : "";
            if (!string.IsNullOrEmpty(text))
            {
                var r = new Rect(Screen.width * 0.5f - size * 8f, Screen.height * 0.72f, size * 16f, size * 2.6f);
                GUI.DrawTexture(r, shade);
                GUI.Label(r, text, prompt);
            }
        }
    }
}
