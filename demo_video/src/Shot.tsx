// AI-generated (Claude Code, Claude Opus 5.5), 2026-11-28.
// One scene of the demo: real screenshots of the running app inside a browser frame, a camera that
// eases toward the part being described, an optional highlight ring, and a caption underneath.
import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { body, C, heading } from "./theme";

export type Beat = {
  at: number; // frame (from scene start) when this beat begins
  src: string; // file in public/shots
  cx: number; // camera centre, 0..1 of the screenshot
  cy: number;
  s: number; // zoom (1 = whole screenshot)
  hl?: [number, number, number, number]; // highlight box x, y, w, h (0..1)
  title?: string;
  body?: string;
};

const WIN_W = 1440;
const WIN_H = 810;
const BAR = 34;
const WIN_X = (1920 - WIN_W) / 2;
const WIN_Y = 40;
const MOVE = 32; // frames for a camera move
const ease = Easing.bezier(0.45, 0, 0.2, 1);

type Cam = { cx: number; cy: number; s: number };
const WIDE: Cam = { cx: 0.5, cy: 0.5, s: 1 };

function camAt(beats: Beat[], f: number): Cam {
  let cam = WIDE;
  beats.forEach((b, i) => {
    const start = b.at + (i === 0 ? 14 : 6);
    if (f < start) return;
    const t = ease(Math.min(1, (f - start) / MOVE));
    const from = cam;
    cam = {
      cx: from.cx + (b.cx - from.cx) * t,
      cy: from.cy + (b.cy - from.cy) * t,
      s: from.s + (b.s - from.s) * t,
    };
  });
  return cam;
}

function transform(cam: Cam) {
  const sw = WIN_W * cam.s;
  const sh = WIN_H * cam.s;
  const tx = Math.min(0, Math.max(WIN_W - sw, WIN_W / 2 - cam.cx * sw));
  const ty = Math.min(0, Math.max(WIN_H - sh, WIN_H / 2 - cam.cy * sh));
  return `translate(${tx}px, ${ty}px) scale(${cam.s})`;
}

export const Shot: React.FC<{ beats: Beat[]; step: string; url?: string }> = ({
  beats,
  step,
  url = "localhost:8501",
}) => {
  const f = useCurrentFrame();
  const cam = camAt(beats, f);
  const current = beats.reduce((acc, b, i) => (f >= b.at ? i : acc), 0);
  const capBeat = [...beats.slice(0, current + 1)].reverse().find((b) => b.title) ?? beats[0];
  // the title animates only when it changes; the body animates whenever a beat brings new text
  const capIdx = beats.indexOf(capBeat);
  let titleIdx = capIdx;
  while (titleIdx > 0 && beats[titleIdx - 1].title === capBeat.title) titleIdx--;
  const fadeIn = (start: number) =>
    interpolate(f - start, [0, 14], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const capIn = fadeIn(beats[titleIdx].at);
  const bodyIn = fadeIn(capBeat.at);

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 30%, ${C.bg} 0%, ${C.bg2} 100%)` }}>
      {/* browser window */}
      <div
        style={{
          position: "absolute",
          left: WIN_X,
          top: WIN_Y,
          width: WIN_W,
          height: WIN_H + BAR,
          borderRadius: 14,
          overflow: "hidden",
          boxShadow: "0 30px 80px rgba(0,0,0,0.45), 0 0 0 1px rgba(255,255,255,0.08)",
          background: C.paper,
        }}
      >
        <div
          style={{
            height: BAR,
            background: "#e9e1d5",
            display: "flex",
            alignItems: "center",
            padding: "0 14px",
            gap: 8,
          }}
        >
          {["#ec6a5e", "#f4bf4f", "#61c554"].map((c) => (
            <div key={c} style={{ width: 12, height: 12, borderRadius: 6, background: c }} />
          ))}
          <div
            style={{
              marginLeft: 18,
              flex: 1,
              maxWidth: 520,
              height: 22,
              borderRadius: 11,
              background: "#fffaf3",
              fontFamily: body,
              fontSize: 13,
              color: "#6b625a",
              display: "flex",
              alignItems: "center",
              paddingLeft: 12,
            }}
          >
            {url}
          </div>
        </div>
        <div style={{ position: "relative", width: WIN_W, height: WIN_H, overflow: "hidden" }}>
          <div
            style={{
              position: "absolute",
              width: WIN_W,
              height: WIN_H,
              transformOrigin: "0 0",
              transform: transform(cam),
            }}
          >
            {beats.map((b, i) => {
              const op = i === 0 ? 1 : interpolate(f - b.at, [0, 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
              const prevSame = i > 0 && beats[i - 1].src === b.src;
              if (prevSame || op === 0) return null;
              return (
                <Img
                  key={i}
                  src={staticFile(`shots/${b.src}`)}
                  style={{ position: "absolute", inset: 0, width: WIN_W, height: WIN_H, opacity: op }}
                />
              );
            })}
            {(() => {
              const b = beats[current];
              if (!b.hl) return null;
              const start = b.at + (current === 0 ? 14 : 6) + MOVE - 4;
              const op = interpolate(f - start, [0, 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
              const pad = 0.004;
              return (
                <div
                  style={{
                    position: "absolute",
                    left: (b.hl[0] - pad) * WIN_W,
                    top: (b.hl[1] - pad * 1.6) * WIN_H,
                    width: (b.hl[2] + 2 * pad) * WIN_W,
                    height: (b.hl[3] + 3.2 * pad) * WIN_H,
                    border: `${3.5 / cam.s}px solid ${C.accent}`,
                    borderRadius: 12 / cam.s,
                    boxShadow: `0 0 0 ${6 / cam.s}px rgba(251,146,60,0.18)`,
                    opacity: op,
                  }}
                />
              );
            })()}
          </div>
        </div>
      </div>

      {/* caption */}
      <div
        style={{
          position: "absolute",
          left: WIN_X,
          width: WIN_W,
          top: WIN_Y + WIN_H + BAR + 26,
          display: "flex",
          gap: 26,
          alignItems: "flex-start",
          opacity: capIn,
          transform: `translateY(${(1 - capIn) * 14}px)`,
        }}
      >
        <div
          style={{
            flexShrink: 0,
            marginTop: 6,
            padding: "6px 16px",
            borderRadius: 999,
            background: C.accent,
            color: C.bg2,
            fontFamily: body,
            fontWeight: 700,
            fontSize: 24,
          }}
        >
          {step}
        </div>
        <div>
          <div style={{ fontFamily: heading, fontWeight: 700, fontSize: 44, color: C.light, lineHeight: 1.15 }}>
            {capBeat.title}
          </div>
          {capBeat.body ? (
            <div style={{ fontFamily: body, fontSize: 27, color: C.muted, marginTop: 6, lineHeight: 1.35, opacity: bodyIn }}>
              {capBeat.body}
            </div>
          ) : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};
