import React from "react";
import type { SceneSpec } from "../types/project";

interface Props {
  scene: SceneSpec;
}

function resolveArmPath(side: "L" | "R", action: string): { pts: string; hand: [number, number] | null } {
  const s = side === "L" ? -1 : 1;
  const sx = 75 + s * 17;
  const sy = 90;
  if (action === "wave") return { pts: `M ${sx} ${sy} Q ${sx + s * 12} ${sy - 4} ${sx + s * 18} ${sy - 20}`, hand: [sx + s * 18, sy - 20] };
  if (action === "point_out") return { pts: `M ${sx} ${sy} L ${sx + s * 28} ${sy - 3}`, hand: [sx + s * 28, sy - 3] };
  if (action === "point_up") return { pts: `M ${sx} ${sy} L ${sx + s * 14} ${sy - 24}`, hand: [sx + s * 14, sy - 24] };
  if (action === "on_hip") return { pts: `M ${sx} ${sy} L ${sx + s * 14} ${sy + 9} L ${sx + s * 2} ${sy + 17}`, hand: [sx + s * 2, sy + 17] };
  if (action === "crossed") return { pts: `M ${sx} ${sy} L ${sx + s * 8} ${sy + 9} L ${sx - s * 10} ${sy + 12}`, hand: null };
  if (action === "on_head") return { pts: `M ${sx} ${sy} L ${sx + s * 18} ${sy - 12} L ${sx + s * 7} ${sy - 32}`, hand: [sx + s * 7, sy - 32] };
  if (action === "rest_on_table") return { pts: `M ${sx} ${sy} L ${sx + s * 10} ${sy + 10} L ${sx + s * 4} ${sy + 15}`, hand: [sx + s * 4, sy + 15] };
  if (action === "hold_prop") return { pts: `M ${sx} ${sy} L ${sx + s * 6} ${sy + 12} L ${sx - s * 4} ${sy + 10}`, hand: [sx - s * 4, sy + 10] };
  return { pts: `M ${sx} ${sy} L ${sx + s * 6} ${sy + 20}`, hand: [sx + s * 6, sy + 20] };
}

export const PosePreview: React.FC<Props> = ({ scene }) => {
  const shirt = scene.character_shirt_color || "#38BDF8";
  const hair = scene.character_hair_color || "#3E2723";
  const eye = scene.eye_state || "normal";
  const mouth = scene.mouth_mode || "auto_lipsync";
  const mood = scene.character_mood || "explaining";
  const pose = scene.pose || "standing";

  const lAct =
    scene.left_arm_action && scene.left_arm_action !== "auto"
      ? scene.left_arm_action
      : pose === "sitting_bed"
      ? "hold_prop"
      : mood === "shocked"
      ? "on_head"
      : mood === "excited"
      ? "point_up"
      : "on_hip";
  const rAct =
    scene.right_arm_action && scene.right_arm_action !== "auto"
      ? scene.right_arm_action
      : pose === "sitting_bed"
      ? "hold_prop"
      : mood === "shocked"
      ? "on_head"
      : mood === "excited"
      ? "point_up"
      : "point_out";

  const legsAct =
    scene.legs_action && scene.legs_action !== "auto"
      ? scene.legs_action
      : pose;

  const torsoShift =
    scene.torso_posture === "lean_forward" ? 4 : scene.torso_posture === "slouch" ? 5 : 0;

  const leftArm = resolveArmPath("L", lAct);
  const rightArm = resolveArmPath("R", rAct);

  return (
    <div
      style={{
        background: "#0b1220",
        border: "1px solid var(--border)",
        borderRadius: 10,
        padding: 8,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        width: 150,
      }}
    >
      <div className="muted" style={{ fontSize: 11, marginBottom: 4 }}>Live Pose Preview</div>
      <svg viewBox="0 0 150 150" width="132" height="132">
        {/* Legs */}
        {legsAct === "sitting_bed" ? (
          <g>
            <rect x="55" y="108" width="40" height="14" rx="6" fill="#334155" stroke="#1C1917" strokeWidth="2.5" />
            <rect x="61" y="110" width="10" height="14" rx="4" fill="#8B5C44" stroke="#1C1917" strokeWidth="2" />
            <rect x="79" y="110" width="10" height="14" rx="4" fill="#8B5C44" stroke="#1C1917" strokeWidth="2" />
          </g>
        ) : legsAct === "sitting_chair" ? (
          <rect x="44" y="112" width="62" height="8" rx="4" fill="#D0A44E" stroke="#1C1917" strokeWidth="2" />
        ) : legsAct === "walk_cycle" ? (
          <g>
            <rect x="57" y="110" width="11" height="26" rx="4" fill="#1E293B" stroke="#1C1917" strokeWidth="2.5" transform="rotate(14 62 110)" />
            <rect x="81" y="110" width="11" height="26" rx="4" fill="#1E293B" stroke="#1C1917" strokeWidth="2.5" transform="rotate(-14 86 110)" />
          </g>
        ) : (
          <g>
            <rect x="60" y="110" width="11" height="26" rx="4" fill="#1E293B" stroke="#1C1917" strokeWidth="2.5" />
            <rect x="79" y="110" width="11" height="26" rx="4" fill="#1E293B" stroke="#1C1917" strokeWidth="2.5" />
          </g>
        )}

        {/* Torso */}
        <g transform={`translate(${torsoShift === 4 ? 3 : 0}, ${torsoShift === 5 ? 3 : 0})`}>
          <rect x="56" y="80" width="38" height="34" rx="12" fill={shirt} stroke="#1C1917" strokeWidth="2.5" />

          {/* Arms */}
          <path d={leftArm.pts} fill="none" stroke="#1C1917" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" />
          <path d={leftArm.pts} fill="none" stroke={shirt} strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
          {leftArm.hand && <circle cx={leftArm.hand[0]} cy={leftArm.hand[1]} r="5" fill="#F5C6A5" stroke="#1C1917" strokeWidth="2" />}

          <path d={rightArm.pts} fill="none" stroke="#1C1917" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" />
          <path d={rightArm.pts} fill="none" stroke={shirt} strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
          {rightArm.hand && <circle cx={rightArm.hand[0]} cy={rightArm.hand[1]} r="5" fill="#F5C6A5" stroke="#1C1917" strokeWidth="2" />}

          {/* Head */}
          <g transform={`translate(${scene.head_action === "tilt_curious" ? 2 : 0}, 0)`}>
            <rect x="48" y="28" width="54" height="54" rx="22" fill="#F5C6A5" stroke="#1C1917" strokeWidth="2.5" />
            <path d="M 48 52 C 48 24, 102 24, 102 52 L 95 45 L 88 53 L 78 44 L 68 53 L 58 45 Z" fill={hair} stroke="#1C1917" strokeWidth="2.5" />

            {/* Eyes */}
            {eye === "half_lidded" ? (
              <g>
                <ellipse cx="64" cy="56" rx="7" ry="3.2" fill="#fff" stroke="#1C1917" strokeWidth="2" />
                <ellipse cx="86" cy="56" rx="7" ry="3.2" fill="#fff" stroke="#1C1917" strokeWidth="2" />
                <circle cx="64" cy="56" r="2" fill="#1C1917" />
                <circle cx="86" cy="56" r="2" fill="#1C1917" />
              </g>
            ) : eye === "wink" ? (
              <g>
                <circle cx="64" cy="56" r="6" fill="#fff" stroke="#1C1917" strokeWidth="2" />
                <circle cx="64" cy="56" r="2.2" fill="#1C1917" />
                <line x1="80" y1="56" x2="92" y2="56" stroke="#1C1917" strokeWidth="2.5" strokeLinecap="round" />
              </g>
            ) : (
              <g>
                <circle cx="64" cy="56" r={eye === "wide" ? 7.5 : 5.5} fill="#fff" stroke="#1C1917" strokeWidth="2" />
                <circle cx="86" cy="56" r={eye === "wide" ? 7.5 : 5.5} fill="#fff" stroke="#1C1917" strokeWidth="2" />
                <circle cx="64" cy="56" r="2.2" fill="#1C1917" />
                <circle cx="86" cy="56" r="2.2" fill="#1C1917" />
                {eye === "teary" && (
                  <g fill="#38BDF8">
                    <circle cx="66" cy="61" r="2.3" />
                    <circle cx="88" cy="61" r="2.3" />
                  </g>
                )}
              </g>
            )}

            {/* Brows */}
            {eye === "angry" ? (
              <g stroke="#1C1917" strokeWidth="2.5" strokeLinecap="round">
                <line x1="57" y1="45" x2="70" y2="49" />
                <line x1="80" y1="49" x2="93" y2="45" />
              </g>
            ) : eye === "sad" || eye === "teary" ? (
              <g stroke="#1C1917" strokeWidth="2.4" strokeLinecap="round">
                <line x1="57" y1="49" x2="70" y2="45" />
                <line x1="80" y1="45" x2="93" y2="49" />
              </g>
            ) : (
              <g stroke="#1C1917" strokeWidth="2.2" strokeLinecap="round">
                <line x1="58" y1="46" x2="69" y2="46" />
                <line x1="81" y1="46" x2="92" y2="46" />
              </g>
            )}

            {/* Mouth */}
            {mouth === "toothy_grin" ? (
              <g>
                <rect x="60" y="67" width="30" height="8" rx="4" fill="#fff" stroke="#1C1917" strokeWidth="2" />
                <line x1="62" y1="71" x2="88" y2="71" stroke="#1C1917" strokeWidth="1.5" />
              </g>
            ) : mouth === "warm_smile" ? (
              <path d="M 64 68 Q 75 76 86 68" fill="none" stroke="#1C1917" strokeWidth="2.5" strokeLinecap="round" />
            ) : mouth === "sad_frown" ? (
              <path d="M 65 74 Q 75 66 85 74" fill="none" stroke="#1C1917" strokeWidth="2.5" strokeLinecap="round" />
            ) : mouth === "shocked_o" ? (
              <ellipse cx="75" cy="71" rx="7" ry="6" fill="#691818" stroke="#1C1917" strokeWidth="2" />
            ) : mouth === "flat_bored" ? (
              <line x1="66" y1="71" x2="84" y2="71" stroke="#1C1917" strokeWidth="2.5" strokeLinecap="round" />
            ) : (
              <rect x="65" y="68" width="20" height="6" rx="3" fill="#691818" stroke="#1C1917" strokeWidth="2" />
            )}
          </g>
        </g>
      </svg>
    </div>
  );
};
