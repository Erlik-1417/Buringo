using UnityEngine;

namespace Favela
{
    /// <summary>
    /// Adaptive third-person camera (v2) for streets and small rooms. Derives from <see cref="HybridCamera"/> (same public API:
    /// yaw, pitch, target, Distance, Openness, so the controller, HUD and tests keep working); the v1 behaviour is untouched.
    ///
    /// Why v1 failed in small rooms: it only shortened the follow distance (1.3 m, down to 0.3 m at walls) along the player's current
    /// view direction, so the capsule filled the frame and the camera ended up inside the room's corner.
    ///
    /// v2 instead keeps a comfortable distance and finds room for it:
    ///  1. Openness (rays around the player + ceiling) blends the preferred distance (3.6 m outdoors, 2.3 m indoors), the
    ///     shoulder offset, the extra height and the field of view (60 -> 68 degrees indoors: more of the room is visible).
    ///  2. If the preferred distance does not fit behind the player, the camera first RISES (extra pitch in 5 degree steps, up to
    ///     <c>maxExtraPitch</c>): a steeper view needs far less horizontal room, so even a 1.6 m bathroom keeps a readable
    ///     over-the-shoulder-from-above view instead of collapsing into a close-up. The first candidate that reaches the comfort
    ///     distance wins; otherwise the roomiest one.
    ///  3. A sideways shoulder offset moves the character out of the screen centre (so it does not hide the room) and shrinks
    ///     when a wall is on that side.
    ///  4. Everything is critically damped (distance eases out slowly, in quickly; pitch and shoulder ease both ways); a final
    ///     sphere cast guarantees the camera never sits inside geometry. The vertical pivot is smoothed so stairs do not make it bob.
    /// The character and walls are never hidden; the body only disappears when the camera is nearly touching it (&lt; 0.45 m).
    /// </summary>
    public class HybridCameraV2 : HybridCamera
    {
        [Header("v2 distances")]
        public float indoorPreferred = 2.3f;       // preferred follow distance in a closed room
        public float comfortDistance = 1.7f;       // a pose closer than this is only accepted when nothing better exists
        public float runDistanceBonus = 0.35f;     // camera drifts back a little while running

        [Header("v2 height and shoulder")]
        public float maxExtraPitch = 54f;          // how far the camera may rise above the player's own pitch to find room
        public float maxPitchHard = 76f;           // absolute pitch limit: in a 1.4 m bathroom the camera ends up almost straight above the player
        public float extraPitchStep = 4f;
        public float maxLowerPitch = 14f;          // how far the camera may DROP below the player's own pitch (low ceilings, stair soffits)
        public float lookAheadTime = 0.45f;        // the fit is also checked where the player will be soon, so the camera closes in early
        public float indoorBasePitchBonus = 6f;    // indoors the camera starts a bit higher
        public float shoulderOutdoor = 0.45f;
        public float shoulderIndoor = 0.30f;
        public float pivotVerticalSmooth = 0.12f;

        [Header("v2 field of view")]
        public float fovOutdoor = 60f;
        public float fovIndoor = 68f;
        public float fovRunKick = 3f;

        [Header("v2 smoothing")]
        public float pitchSmoothTime = 0.30f;
        public float shoulderSmoothTime = 0.25f;
        public float feelerExtraRadius = 0.12f;      // target poses are tested with a fatter sphere than the final safety cast, so the camera starts closing in early and gently
        public float distanceInSmoothTime = 0.18f;   // closing in (obstacle): quick but not instant
        public float distanceOutSmoothTime = 0.45f;  // restoring the preferred distance: slow
        public float closeMaxSpeed = 6f;             // m/s: the camera never zooms in faster than this (the safety cast still prevents clipping)
        public float pitchMaxSpeed = 90f;            // deg/s
        public float hardBodyHideDistance = 0.45f;

        // diagnostics (read by the camera test)
        public float ExtraPitch { get; private set; }
        public float Shoulder { get; private set; }
        public float Fov { get; private set; }
        public readonly System.Collections.Generic.List<string> SnapLog = new System.Collections.Generic.List<string>();   // per-frame distance jumps > 0.12 m
        float lastDistanceLogged;
        public bool Constrained { get; private set; }   // true when the comfort distance did not fit even after rising

        float extraVel, shoulderVel, distVel, fovVel, pivotYVel, pivotY;
        bool ready;
        Camera cam;

        protected override void LateUpdate()
        {
            if (target == null) return;
            float dt = Time.deltaTime;
            if (cam == null) cam = GetComponent<Camera>();
            if (controller != null)
            {
                Vector2 look = controller.Frame.look;
                yaw += look.x * lookSensitivity;
                pitch = Mathf.Clamp(pitch - look.y * lookSensitivity, minPitch, maxPitch);
            }

            // smoothed vertical pivot (stairs, step-ups); horizontal follows exactly so the camera never lags into a wall
            float rawY = target.position.y + pivotHeight;
            if (!ready) pivotY = rawY; else pivotY = Mathf.SmoothDamp(pivotY, rawY, ref pivotYVel, pivotVerticalSmooth, Mathf.Infinity, dt);
            Vector3 pivot = new Vector3(target.position.x, pivotY, target.position.z);

            float openNow = MeasureOpenness(target.position + Vector3.up * pivotHeight);
            Openness = ready ? Mathf.SmoothDamp(Openness, openNow, ref opennessVelocity, opennessSmoothTime, Mathf.Infinity, dt) : openNow;
            float open01 = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(indoorBelow, outdoorAbove, Openness));   // 0 closed room .. 1 street
            float speedKick = controller != null ? Mathf.Clamp01((new Vector2(controller.Velocity.x, controller.Velocity.z).magnitude - controller.walkSpeed) / Mathf.Max(0.1f, controller.runSpeed - controller.walkSpeed)) : 0f;
            DesiredDistance = Mathf.Lerp(indoorPreferred, outdoorDistance, open01) + runDistanceBonus * speedKick;

            // 1. find the smallest pitch change (up first, then down, alternating) at which the preferred distance fits,
            //    both where the player is and where they will be in a moment
            float basePitch = pitch + indoorBasePitchBonus * (1f - open01);
            float comfort = Mathf.Min(comfortDistance, DesiredDistance);
            Vector3 ahead = LookAheadPivot(pivot);
            float bestExtra = 0f, bestDist = -1f;
            bool found = false;
            for (int k = 0; k <= 2 * Mathf.CeilToInt(maxExtraPitch / extraPitchStep) && !found; k++)
            {
                float extra = (k % 2 == 1 ? 1 : -1) * ((k + 1) / 2) * extraPitchStep;   // 0, +s, -s, +2s, -2s ...
                if (k == 0) extra = 0f;
                if (extra > maxExtraPitch || extra < -maxLowerPitch) continue;
                float p = Mathf.Clamp(basePitch + extra, 0f, maxPitchHard);
                Vector3 dir = Quaternion.Euler(p, yaw, 0f) * Vector3.back;
                float fit = Mathf.Min(Fit(pivot, dir, DesiredDistance), Fit(ahead, dir, DesiredDistance));
                if (fit > bestDist + 0.01f) { bestDist = fit; bestExtra = extra; }
                if (fit >= DesiredDistance - 0.02f || fit >= comfort) { bestDist = fit; bestExtra = extra; found = true; }
            }
            Constrained = !found;

            // 2. smooth the chosen pose
            ExtraPitch = ready ? Mathf.SmoothDamp(ExtraPitch, bestExtra, ref extraVel, pitchSmoothTime, pitchMaxSpeed, dt) : bestExtra;
            float pitchNow = Mathf.Clamp(basePitch + ExtraPitch, 0f, maxPitchHard);
            Quaternion rot = Quaternion.Euler(pitchNow, yaw, 0f);
            Vector3 back = rot * Vector3.back, right = rot * Vector3.right;

            float want = Mathf.Min(DesiredDistance, Fit(pivot, back, DesiredDistance), Fit(ahead, back, DesiredDistance));
            if (!ready) Distance = want;
            else Distance = Mathf.SmoothDamp(Distance, want, ref distVel, want < Distance ? distanceInSmoothTime : distanceOutSmoothTime, want < Distance ? closeMaxSpeed : Mathf.Infinity, dt);

            // 3. shoulder offset: the largest of full / 60% / 30% / 0 whose COMPOSITE pose (back + sideways) is free, so the camera
            //    never has to be shoved forward by a door jamb or a side wall. It closes quickly and re-opens slowly.
            float shoulderMax = Mathf.Lerp(shoulderIndoor, shoulderOutdoor, open01), shoulderWant = 0f;
            float centre = Mathf.Min(DesiredDistance, Fit(pivot, back, DesiredDistance));
            foreach (float k in new[] { 1f, 0.6f, 0.3f })
            {
                Vector3 off = back * Mathf.Max(centre, 0.3f) + right * (shoulderMax * k);
                if (!Blocked(pivot, off) && !Blocked(ahead, off)) { shoulderWant = shoulderMax * k; break; }
            }
            Shoulder = ready ? Mathf.SmoothDamp(Shoulder, shoulderWant, ref shoulderVel, shoulderWant < Shoulder ? 0.08f : 0.40f, Mathf.Infinity, dt) : shoulderWant;

            // 4. safety: the final pose must be free. A lateral correction (less shoulder) is tried before any zoom, because moving
            //    the camera 0.3 m sideways is far less disturbing than snapping it 1 m closer.
            Vector3 offset = back * Distance + right * Shoulder;
            if (Blocked(pivot, offset))
            {
                bool resolved = false;
                foreach (float k in new[] { 0.5f, 0f })
                {
                    Vector3 off = back * Distance + right * (Shoulder * k);
                    if (!Blocked(pivot, off)) { Shoulder *= k; shoulderVel = 0f; offset = off; resolved = true; break; }
                }
                if (!resolved)
                {
                    float len = offset.magnitude;
                    if (Physics.SphereCast(pivot, collisionRadius, offset / len, out var hit, len + collisionPadding, ~0, QueryTriggerInteraction.Ignore))
                    {
                        float safe = Mathf.Max(minDistance, hit.distance - collisionPadding);
                        offset *= Mathf.Clamp01(safe / len);
                        Distance = Mathf.Min(Distance, Distance * Mathf.Clamp01(safe / len));
                        distVel = 0f;
                    }
                }
            }
            // moving obstacles (a swinging door leaf) can enter the camera between casts: shrink the pose until it is free
            for (int i = 0; i < 6 && Overlaps(pivot + offset); i++) offset *= 0.7f;
            transform.SetPositionAndRotation(pivot + offset, rot);
            if (ready && Mathf.Abs(Distance - lastDistanceLogged) > 0.12f && SnapLog.Count < 12)
                SnapLog.Add($"t={Time.time:0.00}s player({-target.position.x:0.00},{-target.position.z:0.00},y{target.position.y:0.00}) distance {lastDistanceLogged:0.00}->{Distance:0.00} want {want:0.00} desired {DesiredDistance:0.00} extraPitch {ExtraPitch:0} shoulder {Shoulder:0.00}");
            lastDistanceLogged = Distance;

            // field of view: wider indoors, a small kick while running
            float fovWant = Mathf.Lerp(fovIndoor, fovOutdoor, open01) + fovRunKick * speedKick;
            Fov = ready ? Mathf.SmoothDamp(Fov, fovWant, ref fovVel, 0.5f, Mathf.Infinity, dt) : fovWant;
            if (cam != null) cam.fieldOfView = Fov;

            if (controller != null && controller.bodyRenderers != null)
                foreach (var r in controller.bodyRenderers) if (r != null) r.enabled = Distance > hardBodyHideDistance;
            ready = true;
        }

        float opennessVelocity;

        bool Blocked(Vector3 from, Vector3 offset)
        {
            float len = offset.magnitude;
            return len > 0.001f && Physics.SphereCast(from, collisionRadius, offset / len, out _, len + collisionPadding, ~0, QueryTriggerInteraction.Ignore);
        }

        /// <summary>Where the pivot will be in <c>lookAheadTime</c> seconds at the current velocity (stopped at the first wall).</summary>
        Vector3 LookAheadPivot(Vector3 pivot)
        {
            if (controller == null) return pivot;
            Vector3 v = controller.Velocity; v.y = 0f;
            Vector3 step = v * lookAheadTime;
            float len = step.magnitude;
            if (len < 0.05f) return pivot;
            if (Physics.SphereCast(pivot, 0.25f, step / len, out var h, len, ~0, QueryTriggerInteraction.Ignore)) return pivot + step / len * Mathf.Max(0f, h.distance - 0.05f);
            return pivot + step;
        }
        readonly Collider[] overlapBuffer = new Collider[8];
        Collider ownCollider;

        bool Overlaps(Vector3 p)
        {
            if (ownCollider == null) ownCollider = target.GetComponent<Collider>();
            int n = Physics.OverlapSphereNonAlloc(p, 0.12f, overlapBuffer, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++) if (overlapBuffer[i] != ownCollider) return true;
            return false;
        }

        /// <summary>Distance (up to <paramref name="want"/>) that is free along <paramref name="dir"/> from the pivot.</summary>
        float Fit(Vector3 pivot, Vector3 dir, float want)
        {
            if (Physics.SphereCast(pivot, collisionRadius + feelerExtraRadius, dir, out var hit, want + collisionPadding, ~0, QueryTriggerInteraction.Ignore))
                return Mathf.Clamp(hit.distance - collisionPadding, 0f, want);
            return want;
        }
    }
}
