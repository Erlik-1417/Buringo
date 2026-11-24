using UnityEngine;

namespace Favela
{
    /// <summary>
    /// Third-person orbit camera that works outdoors and in small rooms.
    /// Mouse orbits (yaw/pitch). The follow distance blends between <c>outdoorDistance</c> and <c>indoorDistance</c> from a cheap
    /// "openness" probe (8 horizontal rays + a ceiling ray). A sphere cast keeps the camera out of walls: it is pulled in at once
    /// and eased back out, so it never lingers inside geometry and never snaps outward.
    /// </summary>
    public class HybridCamera : MonoBehaviour
    {
        public PlayableController controller;   // look input; also owns the body renderers hidden when very close
        public Transform target;
        public float yaw;
        public float pitch = 14f;
        public float lookSensitivity = 2.2f;
        public float minPitch = -20f, maxPitch = 55f;
        public float pivotHeight = 1.5f;

        [Header("Distance")]
        public float outdoorDistance = 3.4f;
        public float indoorDistance = 1.3f;
        public float minDistance = 0.3f;
        public float collisionRadius = 0.2f;
        public float collisionPadding = 0.05f;
        public float opennessSmoothTime = 0.45f;
        public float distanceSmoothTime = 0.30f;
        public float bodyHideDistance = 0.8f;

        [Header("Openness probe")]
        public float probeRange = 5f;
        public float ceilingRange = 3.5f;
        public float indoorBelow = 0.12f;       // openness at/below this = full indoor distance
        public float outdoorAbove = 0.50f;      // openness at/above this = full outdoor distance

        /// <summary>0 = confined room, 1 = wide open (smoothed).</summary>
        public float Openness { get; protected set; } = 1f;
        public float Distance { get; protected set; }
        public float DesiredDistance { get; protected set; }

        float opennessVel, distanceVel;
        bool initialised;

        protected virtual void LateUpdate()
        {
            if (target == null) return;
            float dt = Time.deltaTime;
            if (controller != null)
            {
                Vector2 look = controller.Frame.look;
                yaw += look.x * lookSensitivity;
                pitch = Mathf.Clamp(pitch - look.y * lookSensitivity, minPitch, maxPitch);
            }

            Vector3 pivot = target.position + Vector3.up * pivotHeight;
            float openNow = MeasureOpenness(pivot);
            Openness = initialised ? Mathf.SmoothDamp(Openness, openNow, ref opennessVel, opennessSmoothTime, Mathf.Infinity, dt) : openNow;
            DesiredDistance = Mathf.Lerp(indoorDistance, outdoorDistance, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(indoorBelow, outdoorAbove, Openness)));

            Quaternion rot = Quaternion.Euler(pitch, yaw, 0f);
            Vector3 back = rot * Vector3.back;
            float allowed = DesiredDistance;
            if (Physics.SphereCast(pivot, collisionRadius, back, out var hit, DesiredDistance + collisionPadding, ~0, QueryTriggerInteraction.Ignore))
                allowed = Mathf.Clamp(hit.distance - collisionPadding, minDistance, DesiredDistance);

            if (!initialised) { Distance = allowed; initialised = true; }
            else if (allowed < Distance) { Distance = allowed; distanceVel = 0f; }   // wall: pull in immediately
            else Distance = Mathf.SmoothDamp(Distance, allowed, ref distanceVel, distanceSmoothTime, Mathf.Infinity, dt);  // free: ease out

            transform.SetPositionAndRotation(pivot + back * Distance, rot);
            if (controller != null && controller.bodyRenderers != null)
                foreach (var r in controller.bodyRenderers) if (r != null) r.enabled = Distance > bodyHideDistance;
        }

        protected float MeasureOpenness(Vector3 pivot)
        {
            Vector3 origin = target.position + Vector3.up;
            float sum = 0f;
            for (int i = 0; i < 8; i++)
            {
                Vector3 dir = Quaternion.Euler(0f, i * 45f, 0f) * Vector3.forward;
                sum += Physics.Raycast(origin, dir, out var h, probeRange, ~0, QueryTriggerInteraction.Ignore) ? h.distance / probeRange : 1f;
            }
            float ceiling = Physics.Raycast(pivot, Vector3.up, out var c, ceilingRange, ~0, QueryTriggerInteraction.Ignore) ? c.distance / ceilingRange : 1f;
            return sum / 8f * ceiling;
        }
    }
}
