using UnityEngine;

namespace Favela
{
    /// <summary>
    /// Hinged door leaf. The transform pivot IS the hinge (set by the Blender export), so opening is a pure rotation about world up.
    /// <c>openAngle</c> is signed and chosen by the Editor builder so the leaf swings into the house.
    /// The leaf keeps its own convex MeshCollider + kinematic Rigidbody; it is never part of the static wall colliders.
    /// </summary>
    public class DoorLeaf : MonoBehaviour
    {
        public float openAngle = 90f;
        public float seconds = 0.35f;

        public bool IsOpen { get; private set; }

        Quaternion closed;
        float amount; // 0 = closed, 1 = open
        bool initialised;

        void Init()
        {
            if (initialised) return;
            closed = transform.rotation;
            initialised = true;
        }

        void Awake() { Init(); }

        public void SetOpen(bool open, bool immediate = false)
        {
            Init();
            IsOpen = open;
            if (!immediate) return;
            amount = open ? 1f : 0f;
            Apply();
        }

        public void Toggle() { SetOpen(!IsOpen); }

        void Update()
        {
            Init();
            float target = IsOpen ? 1f : 0f;
            if (Mathf.Approximately(amount, target)) return;
            amount = Mathf.MoveTowards(amount, target, Time.deltaTime / Mathf.Max(0.05f, seconds));
            Apply();
        }

        void Apply()
        {
            transform.rotation = Quaternion.AngleAxis(openAngle * amount, Vector3.up) * closed;
            Physics.SyncTransforms();
        }

        public Vector3 Center()
        {
            var r = GetComponent<Renderer>();
            return r != null ? r.bounds.center : transform.position;
        }
    }
}
