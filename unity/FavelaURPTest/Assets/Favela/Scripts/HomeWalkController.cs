using UnityEngine;

namespace Favela
{
    /// <summary>
    /// Minimal third-person walker for the player-home test: CharacterController (1.8 m x r 0.3 m), a follow camera that is
    /// pulled in by walls, and E to open/close the nearest door. Legacy Input Manager (no extra package).
    /// The automated self test drives the SAME TickWorld() path; only the keyboard/mouse reads in Update() are not exercised by it.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class HomeWalkController : MonoBehaviour
    {
        public Transform cam;
        public Renderer body;               // hidden while the camera is squeezed closer than bodyHideDistance (small rooms)
        public float bodyHideDistance = 0.9f;
        public DoorLeaf[] doors;
        public float walkSpeed = 1.6f;
        public float gravity = -14f;
        public float mouseSensitivity = 2.5f;
        public float camDistance = 2.2f;
        public float camHeight = 1.55f;
        public float camMinDistance = 0.35f;
        public float camRadius = 0.2f;
        public float interactRange = 1.8f;
        public float yaw;
        public bool manualInput = true;

        /// <summary>Distance between player head and camera after wall pull-in (smaller = more cramped).</summary>
        public float LastCameraDistance { get; private set; }

        CharacterController cc;
        float vy;

        void Awake() { cc = GetComponent<CharacterController>(); }

        void Update()
        {
            if (!manualInput) return;
            yaw += Input.GetAxis("Mouse X") * mouseSensitivity;
            var move = new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical"));
            if (Input.GetKeyDown(KeyCode.E)) Interact();
            Tick(move, Time.deltaTime);
        }

        /// <summary>Camera-relative input (x = right, y = forward).</summary>
        public void Tick(Vector2 move, float dt)
        {
            TickWorld(Quaternion.Euler(0f, yaw, 0f) * new Vector3(move.x, 0f, move.y), dt);
        }

        /// <summary>World-space walking direction (horizontal part used).</summary>
        public void TickWorld(Vector3 wish, float dt)
        {
            wish.y = 0f;
            if (wish.sqrMagnitude > 1f) wish.Normalize();
            vy = cc.isGrounded ? -2f : vy + gravity * dt;
            cc.Move((wish * walkSpeed + Vector3.up * vy) * dt);
            UpdateCamera();
        }

        public void Interact()
        {
            DoorLeaf best = null;
            float bestD = interactRange;
            foreach (var d in doors)
            {
                if (d == null) continue;
                Vector3 delta = d.Center() - transform.position;
                delta.y = 0f;
                if (delta.magnitude < bestD) { bestD = delta.magnitude; best = d; }
            }
            if (best != null) best.Toggle();
        }

        void UpdateCamera()
        {
            if (cam == null) return;
            Vector3 head = transform.position + Vector3.up * camHeight;
            Vector3 dir = Quaternion.Euler(0f, yaw, 0f) * Vector3.back * camDistance + Vector3.up * 0.25f;
            float dist = dir.magnitude;
            dir /= dist;
            float d = dist;
            if (Physics.SphereCast(head, camRadius, dir, out var hit, dist, ~0, QueryTriggerInteraction.Ignore))
                d = Mathf.Max(camMinDistance, hit.distance);
            LastCameraDistance = d;
            if (body != null) body.enabled = d > bodyHideDistance;
            cam.position = head + dir * d;
            cam.rotation = Quaternion.LookRotation(head - cam.position, Vector3.up);
        }
    }
}
