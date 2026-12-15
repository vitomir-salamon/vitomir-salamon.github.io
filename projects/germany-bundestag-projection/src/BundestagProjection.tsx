import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { loadFont } from "@remotion/fonts";
import data from "./data.json";

// ---------- brand (light theme, from brands/eumd/brand.py) ----------
const GROUND = "#F5F7FC";
const TEXT = "#0A1F44";
const TEXT_SOFT = "#3D4F73";
const MUTED = "#6B7A99";
const LINE = "#C9D3E6";
const ACCENT = "#F2B705";
const FONT = "Titillium Web";

for (const [w, f] of [
  ["400", "TitilliumWeb-Regular.ttf"],
  ["600", "TitilliumWeb-SemiBold.ttf"],
  ["700", "TitilliumWeb-Bold.ttf"],
] as const) {
  loadFont({ family: FONT, url: staticFile(`fonts/${f}`), weight: w });
}

// ---------- parties (docs/izbori.md colours; CSU = slate grey so it never reads as CDU black or AfD blue) ----------
type P = "AfD" | "CDU" | "GRÜNE" | "SPD" | "CSU" | "DIE LINKE";
const PARTY: { key: P; color: string; file: string; leader: string }[] = [
  { key: "AfD", color: "#009EE0", file: "afd", leader: "Weidel" },
  { key: "CDU", color: "#1A1A1A", file: "cdu", leader: "Merz" },
  { key: "GRÜNE", color: "#46962B", file: "gruene", leader: "Brantner" },
  { key: "SPD", color: "#E3000F", file: "spd", leader: "Klingbeil" },
  { key: "CSU", color: "#8C96A8", file: "csu", leader: "Söder" },
  { key: "DIE LINKE", color: "#BE3075", file: "linke", leader: "Reichinnek" },
];
const COLOR: Record<string, string> = Object.fromEntries(PARTY.map((p) => [p.key, p.color]));

// ---------- timeline (30 fps, 450 frames = 15 s) ----------
const POP_START = 4; // districts light up west -> east (2025 result)
const POP_SPAN = 36;
const FLIP_START = 78; // polls applied: districts that change hands flip west -> east
const FLIP_SPAN = 165;
const FLIP_LEN = 12;
const FOCUS_IN = 268; // only flipped districts stay in full colour
const FOCUS_OUT = 352;
const END_ACCENT = 372;

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = Easing.bezier(0.16, 1, 0.3, 1);

const W = data.width;
const H = data.height;
const hash = (n: number) => {
  const x = Math.sin(n * 12.9898) * 43758.5453;
  return x - Math.floor(x);
};

type D = (typeof data.districts)[number];
const districts = data.districts.map((d: D) => {
  const flips = d.w25 !== d.proj;
  return {
    ...d,
    flips,
    pop: POP_START + (d.cx / W) * POP_SPAN + hash(d.id) * 6,
    flipAt: flips ? FLIP_START + (d.cx / W) * FLIP_SPAN + hash(d.id + 7) * 14 : Infinity,
  };
});
const FLIPS = districts.filter((d) => d.flips).length;

// ---------- layout ----------
const M = 72;
const MAP_W = 700;
const MAP_SCALE = MAP_W / W;
const MAP_H = H * MAP_SCALE;
const MAP_X = 222;
const MAP_Y = 430;
const BOARD_Y = 1378;
const COL_W = (960 - M) / PARTY.length;
const CIRCLE = 112;

export const BundestagProjection: React.FC = () => {
  const frame = useCurrentFrame();

  const owner = (d: (typeof districts)[number]) =>
    frame >= d.flipAt + FLIP_LEN / 2 ? d.proj : d.w25;
  const counts: Record<string, number> = {};
  for (const d of districts) {
    if (frame >= d.pop) counts[owner(d)] = (counts[owner(d)] ?? 0) + 1;
  }
  const flippedSoFar = districts.filter((d) => frame >= d.flipAt + FLIP_LEN / 2).length;

  const focus = interpolate(frame, [FOCUS_IN, FOCUS_IN + 14, FOCUS_OUT, FOCUS_OUT + 14], [0, 1, 1, 0], clamp);
  const label1 = interpolate(frame, [FLIP_START - 10, FLIP_START], [1, 0], clamp);
  const label2 = interpolate(frame, [FLIP_START - 4, FLIP_START + 8], [0, 1], clamp);

  return (
    <AbsoluteFill style={{ backgroundColor: GROUND, fontFamily: FONT, color: TEXT }}>
      {/* ---------- title ---------- */}
      <div style={{ position: "absolute", left: M, top: 138, width: 740 }}>
        <div style={{ fontSize: 60, fontWeight: 700, lineHeight: "62px", letterSpacing: -0.5 }}>
          With today's polls, AfD
        </div>
        <div style={{ fontSize: 60, fontWeight: 700, lineHeight: "62px", letterSpacing: -0.5 }}>
          would come first in 117 of
        </div>
        <div style={{ fontSize: 60, fontWeight: 700, lineHeight: "62px", letterSpacing: -0.5, display: "flex", alignItems: "center" }}>
          <Img src={staticFile("img/flag_de.png")} style={{ width: 56, height: 42, marginRight: 14, outline: `1px solid ${LINE}` }} />
          Germany's 299 districts
        </div>
        <div style={{ width: 140, height: 5, background: ACCENT, marginTop: 14 }} />
        <div style={{ fontSize: 28, lineHeight: "34px", color: TEXT_SOFT, marginTop: 12 }}>
          Leader in first votes if 2025 results move with today's polls
        </div>
      </div>
      <Img
        src={staticFile("img/eumd_lockup.png")}
        style={{ position: "absolute", left: 1080 - M - 250, top: 132, width: 250 }}
      />

      {/* ---------- map ---------- */}
      <div
        style={{
          position: "absolute",
          left: MAP_X,
          top: MAP_Y,
          width: MAP_W,
          height: MAP_H,
          perspective: 1900,
        }}
      >
        <div
          style={{
            width: "100%",
            height: "100%",
            transformOrigin: "50% 60%",
            rotate: `x ${interpolate(frame, [0, 70, 450], [24, 9, 5], { ...clamp, easing: Easing.bezier(0.33, 1, 0.68, 1) })}deg`,
            scale: interpolate(frame, [0, 70, 450], [0.94, 1, 1.025], { ...clamp, easing: Easing.bezier(0.33, 1, 0.68, 1) }),
            translate: `0px ${interpolate(frame, [0, 70], [26, 0], { ...clamp, easing: ease })}px`,
          }}
        >
          <svg viewBox={`0 0 ${W} ${H}`} width={MAP_W} height={MAP_H} style={{ overflow: "visible" }}>
            <defs>
              <filter id="soft" x="-10%" y="-10%" width="120%" height="130%">
                <feGaussianBlur stdDeviation="14" />
              </filter>
            </defs>
            {/* slab: shadow + thickness */}
            <path d={data.outline} fill="#0A1F44" opacity={0.16} transform="translate(6 30)" filter="url(#soft)" />
            <path d={data.outline} fill="#AEBBD3" transform="translate(0 11)" />
            <path d={data.outline} fill="#DCE3F0" />
            {districts.map((d) => {
              const appear = interpolate(frame, [d.pop, d.pop + 10], [0, 1], { ...clamp, easing: ease });
              const fp = d.flips ? interpolate(frame, [d.flipAt, d.flipAt + FLIP_LEN], [0, 1], clamp) : 0;
              const sy = d.flips ? Math.max(0.04, Math.abs(Math.cos(Math.PI * fp))) : 1;
              const lift = d.flips ? Math.sin(Math.PI * fp) * 0.18 : 0;
              const dim = d.flips ? 1 : 1 - 0.72 * focus;
              return (
                <path
                  key={d.id}
                  d={d.d}
                  fill={COLOR[owner(d)]}
                  stroke={GROUND}
                  strokeWidth={0.9}
                  strokeLinejoin="round"
                  opacity={appear * dim}
                  style={{
                    transformBox: "fill-box",
                    transformOrigin: "center",
                    transform: `scale(${(0.7 + 0.3 * appear) * (1 + lift)}, ${(0.7 + 0.3 * appear) * sy * (1 + lift)})`,
                  }}
                />
              );
            })}
          </svg>
        </div>
      </div>

      {/* ---------- phase label (over the North Sea) ---------- */}
      <div style={{ position: "absolute", left: M, top: MAP_Y - 20, fontSize: 36, fontWeight: 600, lineHeight: "42px" }}>
        <div style={{ position: "absolute", opacity: label1, whiteSpace: "nowrap" }}>2025 election</div>
        <div style={{ position: "absolute", opacity: label2, whiteSpace: "nowrap" }}>
          <div>With today's polls</div>
          <div
            style={{
              fontSize: 136,
              lineHeight: "136px",
              fontWeight: 700,
              letterSpacing: -3,
              fontVariantNumeric: "tabular-nums",
              marginTop: 2,
            }}
          >
            {flippedSoFar}
          </div>
          <div style={{ fontWeight: 400, color: TEXT_SOFT }}>districts</div>
          <div style={{ fontWeight: 400, color: TEXT_SOFT }}>change hands</div>
        </div>
      </div>

      {/* ---------- scoreboard = legend (visible from frame 0) ---------- */}
      {PARTY.map((p, i) => {
        const x = M + i * COL_W;
        const n = counts[p.key] ?? 0;
        const isTop = p.key === "AfD";
        const accent = isTop ? interpolate(frame, [END_ACCENT, END_ACCENT + 14], [0, 1], { ...clamp, easing: ease }) : 0;
        return (
          <div key={p.key} style={{ position: "absolute", left: x, top: BOARD_Y, width: COL_W, display: "flex", flexDirection: "column", alignItems: "center" }}>
            <div
              style={{
                width: CIRCLE,
                height: CIRCLE,
                borderRadius: "50%",
                overflow: "hidden",
                boxShadow: `0 0 0 5px ${p.color}`,
              }}
            >
              <Img src={staticFile(`img/face_${p.file}_sq.jpg`)} style={{ width: CIRCLE, height: CIRCLE, objectFit: "cover" }} />
            </div>
            <div style={{ height: 44, marginTop: 12, display: "flex", alignItems: "center" }}>
              <Img src={staticFile(`img/logo_${p.file}.png`)} style={{ maxHeight: 42, maxWidth: COL_W - 14, objectFit: "contain" }} />
            </div>
            <div style={{ fontSize: 46, fontWeight: 700, lineHeight: "48px", color: p.color, fontVariantNumeric: "tabular-nums", marginTop: 4 }}>
              {n}
            </div>
            <div style={{ width: 64 * accent, height: 5, background: ACCENT, marginTop: 2 }} />
            <div style={{ fontSize: 22, lineHeight: "26px", color: TEXT_SOFT, marginTop: 2 }}>{p.leader}</div>
          </div>
        );
      })}

      {/* ---------- footer ---------- */}
      <div style={{ position: "absolute", left: M, top: 1652, width: 888, fontSize: 19, lineHeight: "24px", color: MUTED }}>
        <div>
          Projection, not a forecast: each district's 2025 first-vote shares × (party's poll average / its 2025 second-vote share).
          Polls: average of the latest poll from 8 institutes, 17 Nov–13 Dec 2026. Polls differ. Districts are not seats.
        </div>
        <div style={{ marginTop: 6 }}>
          Source: Die Bundeswahlleiterin, wahlrecht.de · Photos: Wikimedia Commons
        </div>
      </div>
      <div style={{ position: "absolute", right: 1080 - 960, top: 1800, fontSize: 22, fontWeight: 600, color: TEXT_SOFT }}>
        @eu_meets_data
      </div>

      {/* ---------- corner frame (below the 120 px safe zone) ---------- */}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <path d={`M36 ${128 + 28} V128 H${36 + 140}`} stroke={ACCENT} strokeWidth={3} fill="none" strokeLinecap="round" />
        <path d={`M${1044 - 28} 128 H1044 V${128 + 28}`} stroke={LINE} strokeWidth={2} fill="none" strokeLinecap="round" />
        <path d={`M36 ${1884 - 28} V1884 H${36 + 28}`} stroke={LINE} strokeWidth={2} fill="none" strokeLinecap="round" />
        <path d={`M${1044 - 28} 1884 H1044 V${1884 - 28}`} stroke={LINE} strokeWidth={2} fill="none" strokeLinecap="round" />
      </svg>

      {/* ---------- grain ---------- */}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: 0.09, mixBlendMode: "multiply" }}>
        <filter id="grain">
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={4} stitchTiles="stitch" />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter="url(#grain)" />
      </svg>
    </AbsoluteFill>
  );
};

export const FLIP_COUNT = FLIPS;
