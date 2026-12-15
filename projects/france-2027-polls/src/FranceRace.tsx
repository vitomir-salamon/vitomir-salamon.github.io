/**
 * EU Meets Data - France 2027 first-round poll average, bar chart race (Mar-Dec 2026).
 * 1080x1920, 15 s, light theme. Numbers come from public/race.json (made by prepare_race.py).
 */
import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { loadFont } from "@remotion/fonts";
import race from "../public/race.json";
import { FR_H, FR_PATH, FR_W } from "./franceMap";

const FONT = "Titillium Web";
loadFont({ family: FONT, url: staticFile("fonts/TitilliumWeb-Regular.ttf"), weight: "400" });
loadFont({ family: FONT, url: staticFile("fonts/TitilliumWeb-Bold.ttf"), weight: "700" });

// brand, light theme (same values as brand.py)
const GROUND = "#F5F7FC";
const TEXT = "#0A1F44";
const TEXT_SOFT = "#3D4F73";
const MUTED = "#6B7A99";
const LINE = "#C9D3E6";
const ACCENT = "#F2B705";
const HIGHLIGHT = "#1F4FD8";
const BLOCS: Record<string, [string, string]> = {
  left: ["#FF6B78", "Left"],
  right_centre: ["#2BB3A6", "Right / centre"],
  far_right: ["#1F4FD8", "Far right"],
  other: ["#9AA6BD", "Other"],
};
const BLOC_OF: Record<string, string> = {
  "Mélenchon": "left", Glucksmann: "left", Tondelier: "left", Roussel: "left", Arthaud: "left", Ruffin: "left",
  Attal: "right_centre", Philippe: "right_centre", Retailleau: "right_centre", Lisnard: "right_centre",
  "Le Pen": "far_right", Zemmour: "far_right", Knafo: "far_right", "Dupont-Aignan": "far_right",
};
const FULL: Record<string, string> = {
  "Le Pen": "Marine Le Pen", "Mélenchon": "Jean-Luc Mélenchon", Glucksmann: "Raphaël Glucksmann",
  Attal: "Gabriel Attal", Philippe: "Édouard Philippe", Retailleau: "Bruno Retailleau", Lisnard: "David Lisnard",
  Zemmour: "Éric Zemmour", Knafo: "Sarah Knafo", Tondelier: "Marine Tondelier", Roussel: "Fabien Roussel",
  Villepin: "Dominique de Villepin", "Dupont-Aignan": "Nicolas Dupont-Aignan", Arthaud: "Nathalie Arthaud",
  Riner: "Teddy Riner", Polony: "Natacha Polony", Ruffin: "François Ruffin",
};

// layout (px)
const W = 1080;
const M = 72;
const TOP = 134; // below the 120 px safe zone
const TOPN = 8;
const CH0 = 557; // first row
const RH = 122; // row height
const PD = 116; // photo circle
const BX0 = M + PD + 24;
const BMAX = W - M - BX0 - 150;
const VMAX = 36;
const TL_Y = CH0 + TOPN * RH + 26; // timeline
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

type Frame = { d: string; x: number; v: number[]; p: number[] };
const FR = race.frames as Frame[];
const CANDS = race.cands as string[];
const PHOTOS = race.photos as Record<string, string>;
const EVENTS = race.events as { t: number; who: string; text: string }[];
const S = race.summary;

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const out = Easing.bezier(0.16, 1, 0.3, 1);

const fmtDate = (iso: string) => {
  const [y, m, d] = iso.split("-").map(Number);
  return `${d} ${MONTHS[m - 1]} ${y}`;
};

const Logo: React.FC<{ x: number; y: number; h: number }> = ({ x, y, h }) => {
    const stars: React.ReactNode[] = [];
  const bars: React.ReactNode[] = [];
  const heights = [6, 10, 14, 18, 22, 26];
  for (let k = 0; k < 12; k++) {
    const a = ((-90 + 30 * k) * Math.PI) / 180;
    const px = 60 + 42 * Math.cos(a);
    const py = 60 + 42 * Math.sin(a);
    if (k >= 1 && k <= 6) {
      const bh = heights[k - 1];
      bars.push(<rect key={k} x={px - 3.5} y={py - bh / 2} width={7} height={bh} fill={TEXT} />);
    } else {
      const pts = Array.from({ length: 10 }, (_, j) => {
        const r = j % 2 === 0 ? 7 : 2.8;
        const an = ((-90 + 36 * j) * Math.PI) / 180;
        return `${px + r * Math.cos(an)},${py + r * Math.sin(an)}`;
      }).join(" ");
      stars.push(<polygon key={k} points={pts} fill={HIGHLIGHT} />);
    }
  }
  return (
    <div style={{ position: "absolute", right: x, top: y, display: "flex", alignItems: "center", gap: h * 0.22 }}>
      <svg width={h} height={h} viewBox="0 0 120 120">
        {stars}
        {bars}
      </svg>
      <div style={{ fontSize: h * 0.52, color: TEXT, whiteSpace: "nowrap" }}>
        <b>EU</b> meets <b>Data</b>
      </div>
    </div>
  );
};

const Face: React.FC<{ name: string; color: string }> = ({ name, color }) => {
  const src = PHOTOS[name];
  return (
    <div
      style={{
        width: PD, height: PD, borderRadius: "50%", overflow: "hidden", boxSizing: "border-box",
        border: `5px solid ${color}`, background: "#DCE2EE", position: "relative",
      }}
    >
      {src ? (
        <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 30%" }} />
      ) : (
        <svg width="100%" height="100%" viewBox="0 0 100 100">
          <circle cx={50} cy={36} r={17} fill="#B9C3D6" />
          <ellipse cx={50} cy={92} rx={36} ry={32} fill="#B9C3D6" />
        </svg>
      )}
    </div>
  );
};

export const FranceRace: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const f = FR[Math.min(frame, FR.length - 1)];
  const date = fmtDate(f.d);

  const activeEvent = EVENTS.filter((e) => t >= e.t && t < e.t + 1.6).slice(-1)[0];
  const activeWho = activeEvent ? activeEvent.who : "";

  // which candidates are drawn (top 8 by smoothed position)
  const shown = CANDS.map((c, i) => ({ c, i, p: f.p[i], v: f.v[i] }))
    .filter((r) => r.p < TOPN + 0.3 && r.v > 0.05)
    .sort((a, b) => b.p - a.p) // lower rows first, climbers paint on top
    .sort((a, b) => Number(a.c === activeWho) - Number(b.c === activeWho)); // highlighted row last

  const push = interpolate(frame, [0, durationInFrames], [1, 1.035], clamp);
  const endK = interpolate(t, [12.5, 13.1], [0, 1], { ...clamp, easing: out });
  const fadeOut = interpolate(frame, [durationInFrames - 12, durationInFrames - 1], [1, 0], clamp);

  // timeline position (0..1 across the period)
  const total = FR[FR.length - 1].x || 1;
  const tl = f.x / total;
  const tlMonth = (m: number) => {
    const startMs = Date.parse(race.start);
    const endMs = Date.parse(race.end);
    return (Date.parse(`2026-${String(m).padStart(2, "0")}-01`) - startMs) / (endMs - startMs);
  };

  const titleLines = ["France 2027 polls: Lisnard surges", "to third, Philippe's support halves"];

  return (
    <AbsoluteFill style={{ backgroundColor: GROUND, fontFamily: FONT, color: TEXT, opacity: fadeOut }}>
      <Img src={staticFile("grain.png")} style={{ position: "absolute", inset: 0, width: 1080, height: 1920 }} />

      {/* background: mainland France, low opacity */}
      <svg
        width={1000 * (FR_W / FR_H)} height={1000} viewBox={`0 0 ${FR_W} ${FR_H}`}
        style={{ position: "absolute", left: 640 - (1000 * (FR_W / FR_H)) / 2, top: 560, opacity: 0.09 }}
      >
        <path d={FR_PATH} fill={TEXT} stroke={TEXT} strokeWidth={2} strokeLinejoin="round" />
      </svg>

      {/* header */}
      <Img src={staticFile("fr.svg")} style={{ position: "absolute", left: M, top: 143, width: 68, height: 51 }} />
      <Logo x={M} y={TOP} h={50} />
      {titleLines.map((l, k) => (
        <div
          key={k}
          style={{
            position: "absolute", left: M, top: 212 + k * 61, fontSize: 58, fontWeight: 700, lineHeight: "58px",
            whiteSpace: "nowrap",
            opacity: interpolate(frame, [k * 3, k * 3 + 10], [0, 1], clamp),
            translate: interpolate(frame, [k * 3, k * 3 + 14], ["0px 30px", "0px 0px"], { ...clamp, easing: out }),
          }}
        >
          {l}
        </div>
      ))}
      <div
        style={{
          position: "absolute", left: M, top: 349, height: 6, background: ACCENT,
          width: interpolate(frame, [8, 22], [0, 96], { ...clamp, easing: out }),
        }}
      />
      <div style={{ position: "absolute", left: M, top: 369, fontSize: 28, color: TEXT_SOFT, lineHeight: "32px" }}>
        Average of all published polls, first round, % of vote
      </div>
      <div style={{ position: "absolute", left: M, top: 417, display: "flex", gap: 34, fontSize: 28 }}>
        {(["left", "right_centre", "far_right", "other"] as const).map((k) => (
          <div key={k} style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ width: 26, height: 26, background: BLOCS[k][0] }} />
            {BLOCS[k][1]}
          </div>
        ))}
      </div>

      {/* chart (slow push-in) */}
      <div style={{ position: "absolute", inset: 0, scale: `${push}`, transformOrigin: "50% 60%" }}>
        <div style={{ position: "absolute", left: M, top: 479, fontSize: 32, fontWeight: 700 }}>Round one</div>
        <div
          style={{
            position: "absolute", right: M, top: 465, fontSize: 58, fontWeight: 700, lineHeight: "58px",
            fontVariantNumeric: "tabular-nums",
          }}
        >
          {date}
        </div>

        {[10, 20, 30].map((g) => (
          <React.Fragment key={g}>
            <div
              style={{
                position: "absolute", left: BX0 + (BMAX * g) / VMAX - 1, top: CH0 - 6, width: 2,
                height: TOPN * RH - 4, background: LINE,
              }}
            />
            <div
              style={{
                position: "absolute", left: BX0 + (BMAX * g) / VMAX - 30, width: 60, textAlign: "center",
                top: CH0 - 34, fontSize: 22, color: MUTED,
              }}
            >
              {g}%
            </div>
          </React.Fragment>
        ))}

        {shown.map(({ c, i, p, v }) => {
          const y = CH0 + p * RH;
          const col = BLOCS[BLOC_OF[c] ?? "other"][0];
          const enter = spring({ frame: frame - 6 - p * 2.5, fps, config: { damping: 200 }, durationInFrames: 22 });
          const al = Math.min(1, Math.max(0, (TOPN - 0.3 - p) / 0.7)) * Math.min(1, v / 0.8);
          const bl = (BMAX * Math.min(v, VMAX)) / VMAX * enter;
          const ev = activeEvent && activeEvent.who === c ? activeEvent : null;
          const evK = ev ? interpolate(t, [ev.t, ev.t + 0.25, ev.t + 1.3, ev.t + 1.6], [0, 1, 1, 0], clamp) : 0;
          return (
            <div key={c} style={{ position: "absolute", left: 0, top: y, width: W, height: RH, opacity: al }}>
              {evK > 0 && (
                <>
                  <div
                    style={{
                      position: "absolute", left: M - 14, right: M - 14, top: 2, bottom: 2,
                      background: GROUND, opacity: evK,
                    }}
                  />
                  <div
                    style={{
                      position: "absolute", left: M - 14, right: M - 14, top: 2, bottom: 2,
                      background: ACCENT, opacity: 0.28 * evK,
                    }}
                  />
                </>
              )}
              <div style={{ position: "absolute", left: M, top: (RH - PD) / 2, scale: `${(0.6 + 0.4 * enter) * (1 + 0.07 * evK)}` }}>
                <Face name={c} color={col} />
              </div>
              <div style={{ position: "absolute", left: BX0, top: 16, fontSize: 30, fontWeight: 700, whiteSpace: "nowrap" }}>
                {FULL[c] ?? c}
              </div>
              <div style={{ position: "absolute", left: BX0, top: 62, height: 44, width: bl, background: col }} />
              <div
                style={{
                  position: "absolute", left: BX0 + bl + 12, top: 58, fontSize: 32, fontWeight: 700,
                  opacity: interpolate(enter, [0.4, 0.8], [0, 1], clamp),
                  fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap",
                }}
              >
                {(v * enter).toFixed(1)}%
              </div>
              {ev && (
                <div
                  style={{
                    position: "absolute", left: BX0 + bl + 120, top: 50, display: "flex", alignItems: "center",
                    opacity: evK, translate: `${interpolate(evK, [0, 1], [24, 0])}px 0px`,
                  }}
                >
                  <div style={{ width: 6, height: 46, background: ACCENT, marginRight: 12 }} />
                  <div style={{ fontSize: 30, fontWeight: 700, whiteSpace: "nowrap" }}>{ev.text}</div>
                </div>
              )}
            </div>
          );
        })}

        {/* timeline: months, moving marker, event ticks */}
        <div style={{ position: "absolute", left: M, top: TL_Y, width: W - 2 * M, height: 2, background: LINE }} />
        <div style={{ position: "absolute", left: M, top: TL_Y - 1, width: (W - 2 * M) * tl, height: 4, background: TEXT }} />
        {[3, 4, 5, 6, 7, 8, 9, 10, 11, 12].map((m) => (
          <div
            key={m}
            style={{
              position: "absolute", left: M + (W - 2 * M) * tlMonth(m) - 30, width: 60, textAlign: "center",
              top: TL_Y + 12, fontSize: 22, color: tl >= tlMonth(m) ? TEXT : MUTED,
            }}
          >
            {MONTHS[m - 1]}
          </div>
        ))}
        {EVENTS.map((e, k) => {
          const ex = FR[Math.min(Math.round(e.t * fps), FR.length - 1)].x / total;
          return t >= e.t ? (
            <div
              key={k}
              style={{
                position: "absolute", left: M + (W - 2 * M) * ex - 3, top: TL_Y - 12, width: 6, height: 26,
                background: ACCENT,
              }}
            />
          ) : null;
        })}
        <div
          style={{
            position: "absolute", left: M + (W - 2 * M) * tl - 9, top: TL_Y - 8, width: 18, height: 18,
            borderRadius: "50%", background: TEXT,
          }}
        />
      </div>

      {/* closing line: two big portraits */}
      <div style={{ position: "absolute", left: M, top: TL_Y + 54, width: W - 2 * M, display: "flex", opacity: endK,
          translate: `0px ${interpolate(endK, [0, 1], [16, 0])}px` }}>
        {[
          { c: "Lisnard", l1: "Lisnard", l2: `${S.lisFirst}% in ${S.lisFirstMonth}, ${S.lisLast}% now`, big: true },
          { c: "Philippe", l1: "Philippe", l2: `${S.phPeak}% at peak, ${S.phLast}% now`, big: false },
        ].map((e) => (
          <div key={e.c} style={{ flex: 1, display: "flex", alignItems: "center", gap: 18 }}>
            <div style={{ width: 110, height: 110, borderRadius: "50%", overflow: "hidden", boxSizing: "border-box",
                border: `6px solid ${e.big ? ACCENT : BLOCS.right_centre[0]}`, flexShrink: 0 }}>
              <Img src={staticFile(PHOTOS[e.c])} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
            </div>
            <div style={{ fontSize: 32, fontWeight: 700, lineHeight: "38px" }}>
              <div>{e.l1}</div>
              <div style={{ fontWeight: 400, fontSize: 30 }}>{e.l2}</div>
            </div>
          </div>
        ))}
      </div>
      {/* footer */}
      <div style={{ position: "absolute", left: M, top: 1746, fontSize: 21, lineHeight: "28px", color: MUTED, width: W - 2 * M }}>
        <div>Source: 54 polls (Ifop, Odoxa, Elabe, Ipsos BVA, OpinionWay, Toluna Harris Interactive, Cluster17,</div>
        <div>YouGov, Verian) via The Rio Times poll tracker / Wikipedia, CC BY 4.0. Main scenario of each poll.</div>
        <div>Average: latest poll per pollster in the past 45 days, weighted by sample size and age; a candidate</div>
        <div>appears once two polls test them. Polls differ. Data to 9 Dec 2026{race.photoCredit ? `. Photos: ${race.photoCredit}` : ""}</div>
      </div>
      <div style={{ position: "absolute", right: M, top: 1858, fontSize: 24, fontWeight: 700 }}>@eu_meets_data</div>
    </AbsoluteFill>
  );
};




