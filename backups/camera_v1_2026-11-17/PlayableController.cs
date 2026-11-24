using System;
using System.Collections.Generic;
using UnityEngine;

namespace Favela
{
    /// <summary>One frame of player intent. Real devices fill it in <see cref="PlayableController.ReadDevices"/>; tests can inject their own.</summary>
    public struct PlayerInput
    {
        public Vector2 move;          // x = right, y = forward (camera relative)
        public Vector2 look;          // mouse delta
        public bool run;
        public bool interactPressed;  // true for exactly one frame
    }

    /// <summary>
    /// Minimal third-person character for the home prototype: WASD (camera relative), Shift to run, gravity and collision through the
    /// existing CharacterController, E to open/close the nearest door. Legacy Input Manager only (no extra package).
    /// Body parts are placeholder primitives.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class PlayableController : MonoBehaviour
    {
        public HybridCamera cameraRig;
        public DoorLeaf[] doors;
        public Renderer[] bodyRenderers;     // hidden by the camera when it is squeezed very close
        public float walkSpeed = 1.6f;
        public float runSpeed = 3.4f;
        public float acceleration = 14f;     // m/s^2 on the ground plane
        public float turnSpeed = 540f;       // deg/s the body turns toward the movement direction
        public float gravity = -18f;
        public float interactRange = 1.8f;   // horizontal distance to the door
        public float interactHeight = 2.0f;  // vertical tolerance, so a door on another floor is never offered
        public float facingDot = 0.35f;      // door must be within ~70 degrees of the camera direction (closer than 0.6 m: always)

        public Func<PlayerInput> inputOverride;   // automated tests only; null = real keyboard and mouse

        public PlayerInput Frame { get; private set; }
        public DoorLeaf NearbyDoor { get; private set; }
        public bool Grounded => cc != null && cc.isGrounded;
        public Vector3 Velocity => horizontal + Vector3.up * vy;

        /// <summary>Text for the on-screen interaction prompt ("" when no door is in reach).</summary>
        public string Prompt => NearbyDoor == null ? "" : (NearbyDoor.IsOpen ? "[E]  Close " : "[E]  Open ") + Label(NearbyDoor);

        static string Label(DoorLeaf d)
        {
            if (d.name.EndsWith("Door_Front")) return "front door";
            if (d.name.EndsWith("Door_East")) return "east door";
            if (d.name.EndsWith("Gate_Balcony")) return "balcony door";
            return "door";
        }

        CharacterController cc;
        Vector3 horizontal;
        float vy;
        readonly Dictionary<DoorLeaf, (float angle, Vector3 inward)> swing = new Dictionary<DoorLeaf, (float, Vector3)>();
        readonly Collider[] overlap = new Collider[16];

        void Awake() { cc = GetComponent<CharacterController>(); }

        void Start()
        {
            if (inputOverride == null) SetCursorLocked(true);
            foreach (var d in doors)   // remember which way each (closed) door was modelled to swing: into the house
            {
                if (d == null) continue;
                Vector3 c = d.Center(), hinge = d.transform.position;
                Vector3 inward = hinge + Quaternion.AngleAxis(d.openAngle, Vector3.up) * (c - hinge) - c;
                inward.y = 0f;
                swing[d] = (d.openAngle, inward.normalized);
            }
        }

        void Update()
        {
            Frame = inputOverride != null ? inputOverride() : ReadDevices();
            Move(Frame, Time.deltaTime);
            UpdateNearbyDoor();
            if (Frame.interactPressed && NearbyDoor != null) ToggleDoor(NearbyDoor);
            GuardDoors();
        }

        /// <summary>A door always swings AWAY from the player, so it never opens into them.</summary>
        void ToggleDoor(DoorLeaf d)
        {
            if (!d.IsOpen && swing.TryGetValue(d, out var s))
            {
                Vector3 fromDoor = transform.position - d.Center();
                fromDoor.y = 0f;
                d.openAngle = Vector3.Dot(fromDoor, s.inward) > 0f ? -s.angle : s.angle;
            }
            d.Toggle();
        }

        /// <summary>A closing door that would hit the player bounces back open instead of pushing through them.</summary>
        void GuardDoors()
        {
            Vector3 mid = transform.TransformPoint(cc.center);
            float half = Mathf.Max(0f, cc.height * 0.5f - cc.radius);
            foreach (var d in doors)
            {
                if (d == null || d.IsOpen) continue;
                var col = d.GetComponent<Collider>();
                if (col == null) continue;
                int n = Physics.OverlapCapsuleNonAlloc(mid - Vector3.up * half, mid + Vector3.up * half, cc.radius + 0.01f, overlap, ~0, QueryTriggerInteraction.Ignore);
                for (int i = 0; i < n; i++) if (overlap[i] == col) { d.SetOpen(true); break; }
            }
        }

        /// <summary>Keyboard and mouse. Esc releases the mouse, a click captures it again.</summary>
        PlayerInput ReadDevices()
        {
            bool locked = Cursor.lockState == CursorLockMode.Locked;
            if (Input.GetKeyDown(KeyCode.Escape)) { SetCursorLocked(false); locked = false; }
            else if (!locked && Input.GetMouseButtonDown(0)) { SetCursorLocked(true); locked = true; }
            return new PlayerInput
            {
                move = new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical")),
                look = locked ? new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y")) : Vector2.zero,
                run = Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift),
                interactPressed = Input.GetKeyDown(KeyCode.E),
            };
        }

        static void SetCursorLocked(bool locked)
        {
            Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !locked;
        }

        void Move(PlayerInput f, float dt)
        {
            Vector2 m = Vector2.ClampMagnitude(f.move, 1f);
            float yaw = cameraRig != null ? cameraRig.yaw : transform.eulerAngles.y;
            Vector3 wish = Quaternion.Euler(0f, yaw, 0f) * new Vector3(m.x, 0f, m.y);
            horizontal = Vector3.MoveTowards(horizontal, wish * (f.run ? runSpeed : walkSpeed), acceleration * dt);
            vy = cc.isGrounded ? -2f : vy + gravity * dt;
            cc.Move((horizontal + Vector3.up * vy) * dt);
            if (wish.sqrMagnitude > 0.01f)
                transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(wish, Vector3.up), turnSpeed * dt);
        }

        void UpdateNearbyDoor()
        {
            DoorLeaf best = null;
            float bestDistance = interactRange;
            Vector3 look = cameraRig != null ? cameraRig.transform.forward : transform.forward;
            look.y = 0f;
            look.Normalize();
            foreach (var d in doors)
            {
                if (d == null) continue;
                Vector3 delta = d.Center() - transform.position;
                if (Mathf.Abs(delta.y) > interactHeight) continue;
                delta.y = 0f;
                float dist = delta.magnitude;
                if (dist >= bestDistance) continue;
                if (dist > 0.6f && Vector3.Dot(delta / dist, look) < facingDot) continue;   // only the door in front of the player
                bestDistance = dist; best = d;
            }
            NearbyDoor = best;
        }

        /// <summary>Stops all motion (used after teleporting in tests).</summary>
        public void ResetMotion() { horizontal = Vector3.zero; vy = 0f; }
    }
}
