import React from "react";
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame } from "remotion";
import { cameraAt, pointToFrame, presence, toFrame, type View } from "./camera";
import type { Card, Cue, Props, Rect, Spot } from "./model";

// The fonts the editors use (Inter, from mxm-kit), in the public folder `render.py` fills.
const fonts = delayRender("Inter");
Promise.all(
  [
    ["Inter-Regular.ttf", "400"],
    ["Inter-SemiBold.ttf", "600"],
  ].map(([file, weight]) => {
    const face = new FontFace("Inter", `url(${staticFile(file)})`, { weight });
    return face.load().then((f) => document.fonts.add(f));
  }),
).then(() => continueRender(fonts));

const pad = (r: Rect, d: number): Rect => [r[0] - d, r[1] - d, r[2] + d, r[3] + d];

// The latest of `items` showing at `t`, with how strongly.
function latest<T extends { start: number; end: number }>(items: T[], t: number, fade = 0.25): [T, number] | null {
  let best: [T, number] | null = null;
  for (const it of items) {
    const a = presence(t, it.start, it.end, fade);
    if (a > 0 && (best === null || it.start >= best[0].start)) best = [it, a];
  }
  return best;
}

// The rest dimmed, the control lit with a ring, what it changes lit less.
const Spotlight: React.FC<{ spot: Spot; alpha: number; v: View; p: Props }> = ({ spot, alpha, v, p }) => {
  const r = toFrame(v, pad(spot.rect, 6));
  const d = spot.display ? toFrame(v, pad(spot.display, 4)) : null;
  const blur = 14;
  return (
    <svg width={p.width} height={p.height} style={{ position: "absolute", inset: 0 }}>
      <defs>
        <filter id="feather" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation={blur} />
        </filter>
        <mask id="hole">
          <rect x={0} y={0} width={p.width} height={p.height} fill="white" />
          <g filter="url(#feather)">
            <rect x={r[0]} y={r[1]} width={r[2] - r[0]} height={r[3] - r[1]} rx={26} fill="black" />
            {d && <rect x={d[0]} y={d[1]} width={d[2] - d[0]} height={d[3] - d[1]} rx={14} fill="#383838" />}
          </g>
        </mask>
      </defs>
      <rect x={0} y={0} width={p.width} height={p.height} fill={p.style.backdrop} opacity={p.style.dim * alpha} mask="url(#hole)" />
      <rect
        x={r[0]}
        y={r[1]}
        width={r[2] - r[0]}
        height={r[3] - r[1]}
        rx={26}
        fill="none"
        stroke={p.style.accent}
        strokeWidth={3}
        opacity={0.92 * alpha}
      />
    </svg>
  );
};

// Where a value card goes: beside the ring where the frame has room, the side away from the
// editor's middle, else above it.
function cardPlace(ring: Rect, p: Props): [number, number] {
  const w = 430;
  const h = 220;
  const y = Math.min(Math.max((ring[1] + ring[3]) / 2 - h / 2, 40), p.height - h - 40);
  if (p.width - ring[2] > w + 140) return [Math.max(ring[2] + 120, p.width * 0.68), y];
  if (ring[0] > w + 140) return [Math.min(ring[0] - 120 - w, p.width * 0.32 - w), y];
  return [Math.min(Math.max(ring[0], 40), p.width - w - 40), Math.max(ring[1] - h - 60, 40)];
}

const ValueCard: React.FC<{ card: Card; alpha: number; v: View; t: number; p: Props }> = ({ card, alpha, v, t, p }) => {
  const ring = toFrame(v, pad(card.ring, 6));
  const [x, y] = cardPlace(ring, p);
  let reading = card.from;
  for (const [at, r] of card.readings) if (at <= t) reading = r;
  const arrow = card.way === "up" ? "↑" : card.way === "down" ? "↓" : "";
  const w = 430;
  const h = 220;
  // The value and the name shrink to fit the card: Inter's letters average about 0.56 em.
  const longest = Math.max(card.from.length, ...card.readings.map(([, r]) => r.length), 1);
  const valueSize = Math.min(72, Math.floor((w - 70) / (0.56 * longest)));
  const nameSize = Math.min(34, Math.floor((w - 72) / (0.56 * Math.max(card.name.length, 1))));
  const fromRight = x > ring[2];
  const lx0 = fromRight ? x : x + w;
  const ly0 = y + h / 2;
  const lx1 = fromRight ? ring[2] : ring[0];
  const ly1 = (ring[1] + ring[3]) / 2;
  return (
    <>
      <svg width={p.width} height={p.height} style={{ position: "absolute", inset: 0, opacity: alpha }}>
        <line x1={lx0} y1={ly0} x2={lx1} y2={ly1} stroke={p.style.accent} strokeWidth={2} opacity={0.8} />
        <circle cx={lx1} cy={ly1} r={6} fill={p.style.accent} />
      </svg>
      <div
        style={{
          position: "absolute",
          left: x,
          top: y,
          width: w,
          height: h,
          opacity: alpha,
          background: "rgba(20,23,30,0.93)",
          border: "2px solid rgba(255,255,255,0.13)",
          borderRadius: 18,
          overflow: "hidden",
          fontFamily: p.style.font,
          boxSizing: "border-box",
        }}
      >
        <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: 8, background: p.style.accent }} />
        <div style={{ position: "absolute", left: 36, top: 22, fontSize: nameSize, fontWeight: 600, color: "#ebeef3", whiteSpace: "nowrap" }}>
          {card.name}
        </div>
        <div
          style={{
            position: "absolute",
            left: 34,
            top: 66 + (72 - valueSize) / 2,
            fontSize: valueSize,
            fontWeight: 600,
            color: p.style.accent,
            whiteSpace: "nowrap",
            fontVariantNumeric: "tabular-nums",
          }}
        >
          {reading}
        </div>
        <div style={{ position: "absolute", left: 36, top: 164, fontSize: 26, fontWeight: 400, color: "#969ca8" }}>
          {card.from ? `from ${card.from}  ${arrow}` : ""}
        </div>
      </div>
    </>
  );
};

// An arrow beside the ring that grows with the drag, the way the value goes.
const DirectionCue: React.FC<{ cue: Cue; alpha: number; v: View; t: number; p: Props }> = ({ cue, alpha, v, t, p }) => {
  const r = toFrame(v, pad(cue.ring, 6));
  const progress = Math.max(0.25, Math.min(1, (t - cue.start) / Math.max(0.01, cue.end - cue.start)));
  const head = 13;
  let x0: number, y0: number, x1: number, y1: number;
  if (cue.axis === "vertical") {
    const x = r[0] - 26;
    const top = r[1] + 8;
    const bottom = r[3] - 8;
    [x0, x1] = [x, x];
    if (cue.way === "down") [y0, y1] = [top, top + (bottom - top) * progress];
    else [y0, y1] = [bottom, bottom - (bottom - top) * progress];
  } else {
    const y = r[3] + 26;
    const left = r[0] + 8;
    const right = r[2] - 8;
    [y0, y1] = [y, y];
    if (cue.way === "right") [x0, x1] = [left, left + (right - left) * progress];
    else [x0, x1] = [right, right - (right - left) * progress];
  }
  const ang = Math.atan2(y1 - y0, x1 - x0);
  const tip: [number, number] = [x1 + Math.cos(ang) * head, y1 + Math.sin(ang) * head];
  const side = (s: number): [number, number] => [x1 + Math.cos(ang + s * Math.PI / 2) * head, y1 + Math.sin(ang + s * Math.PI / 2) * head];
  const [a, b] = [side(1), side(-1)];
  return (
    <svg width={p.width} height={p.height} style={{ position: "absolute", inset: 0, opacity: alpha }}>
      <defs>
        <linearGradient id="trail" gradientUnits="userSpaceOnUse" x1={x0} y1={y0} x2={x1} y2={y1}>
          <stop offset="0" stopColor={p.style.accent} stopOpacity={0.1} />
          <stop offset="1" stopColor={p.style.accent} stopOpacity={0.9} />
        </linearGradient>
      </defs>
      <line x1={x0} y1={y0} x2={x1} y2={y1} stroke="url(#trail)" strokeWidth={6} strokeLinecap="round" />
      <polygon points={`${tip[0]},${tip[1]} ${a[0]},${a[1]} ${b[0]},${b[1]}`} fill={p.style.accent} opacity={0.95} />
    </svg>
  );
};

// Where the pointer is at `t`, between its logged points.
function pointerAt(track: Props["pointer"], t: number): [number, number, boolean] | null {
  if (track.length === 0 || t < track[0][0]) return null;
  let lo = 0;
  let hi = track.length - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (track[mid][0] <= t) lo = mid;
    else hi = mid - 1;
  }
  const a = track[lo];
  const b = track[Math.min(lo + 1, track.length - 1)];
  const f = b[0] > a[0] ? Math.min(1, (t - a[0]) / (b[0] - a[0])) : 0;
  return [a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] === 1];
}

const Cursor: React.FC<{ p: Props; v: View; t: number }> = ({ p, v, t }) => {
  const at = pointerAt(p.pointer, t);
  if (!at) return null;
  const [cx, cy, pressed] = at;
  if (cx < 0 || cy < 0 || cx > p.capture.width || cy > p.capture.height) return null; // parked
  const [x, y] = pointToFrame(v, cx, cy);
  const k = 1.25 * 2 * 0.5; // the style frame's arrow, at the frame's scale
  const pts = [[0, 0], [0, 34], [9, 26], [15, 40], [21, 37], [15, 24], [27, 24]]
    .map(([px, py]) => `${x + px * k},${y + py * k}`)
    .join(" ");
  return (
    <svg width={p.width} height={p.height} style={{ position: "absolute", inset: 0 }}>
      {pressed && <circle cx={x} cy={y} r={9} fill={p.style.accent} opacity={0.85} />}
      <polygon points={pts} fill="white" stroke="#0a0c10" strokeWidth={2} strokeLinejoin="round" />
    </svg>
  );
};

const Ripples: React.FC<{ p: Props; v: View; t: number }> = ({ p, v, t }) => {
  const life = 0.45;
  const live = p.presses.filter(([at]) => t >= at && t < at + life);
  return (
    <svg width={p.width} height={p.height} style={{ position: "absolute", inset: 0 }}>
      {live.map(([at, cx, cy], i) => {
        const f = (t - at) / life;
        const [x, y] = pointToFrame(v, cx, cy);
        return <circle key={i} cx={x} cy={y} r={10 + 50 * f} fill="none" stroke={p.style.accent} strokeWidth={4 * (1 - f) + 1} opacity={1 - f} />;
      })}
    </svg>
  );
};

const Texts: React.FC<{ p: Props; t: number }> = ({ p, t }) => {
  const shown = p.texts.map((x) => [x, presence(t, x.start, x.end, 0.3)] as const).filter(([, a]) => a > 0);
  return (
    <>
      {shown.map(([x, a], i) =>
        x.kind === "title" ? (
          <AbsoluteFill key={i} style={{ justifyContent: "center", alignItems: "center", opacity: a }}>
            <div style={{ fontFamily: p.style.font, fontWeight: 600, fontSize: 96, color: "#ebeef3", textShadow: "0 4px 30px rgba(0,0,0,0.6)" }}>
              {x.text}
            </div>
          </AbsoluteFill>
        ) : (
          <div
            key={i}
            style={{
              position: "absolute",
              left: 80,
              bottom: 80,
              maxWidth: 1100,
              padding: "18px 28px",
              opacity: a,
              background: "rgba(20,23,30,0.93)",
              borderLeft: `8px solid ${p.style.accent}`,
              borderRadius: 12,
              fontFamily: p.style.font,
              fontWeight: 600,
              fontSize: 40,
              color: "#ebeef3",
            }}
          >
            {x.text}
          </div>
        ),
      )}
    </>
  );
};

// Everything drawn over the picture, on the same camera, on a transparent ground: the top track.
export const Overlay: React.FC<Props> = (p) => {
  const t = useCurrentFrame() / p.fps;
  const v = cameraAt(p.camera, t);
  const spot = latest(p.spots, t);
  const card = latest(p.cards, t);
  const cue = latest(p.cues, t, 0.15);
  return (
    <AbsoluteFill>
      {spot && <Spotlight spot={spot[0]} alpha={spot[1]} v={v} p={p} />}
      {cue && <DirectionCue cue={cue[0]} alpha={cue[1]} v={v} t={t} p={p} />}
      {card && <ValueCard card={card[0]} alpha={card[1]} v={v} t={t} p={p} />}
      <Ripples p={p} v={v} t={t} />
      <Cursor p={p} v={v} t={t} />
      <Texts p={p} t={t} />
    </AbsoluteFill>
  );
};
