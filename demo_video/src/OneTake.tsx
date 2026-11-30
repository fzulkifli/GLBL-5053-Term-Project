// AI-generated (Claude Code, Claude Opus 5.5), 2026-11-28, at the user's request (continuous one-take with a mouse).
// Plays public/take.mp4 (a real recording of the app made by capture/record_take.py) inside a browser frame.
// Captions and camera moves come from src/take.json, written by the same recording run, so they line up with
// what the cursor is doing. Caption figures are copied from what the app showed in the recording.
import React from "react";
import { AbsoluteFill, Easing, Sequence, interpolate, staticFile, useCurrentFrame } from "remotion";
import { Video } from "@remotion/media";
import take from "./take.json";
import { body, C, FPS, heading } from "./theme";

const WIN_W = 1440;
const WIN_H = 810;
const BAR = 34;
const WIN_X = (1920 - WIN_W) / 2;
const WIN_Y = 40;
const MOVE = 1.1; // seconds per camera move
const MAX_ZOOM = 1.35;
const ease = Easing.bezier(0.45, 0, 0.2, 1);

type Cam = { cx: number; cy: number; s: number };

export const TAKE_FRAMES = Math.ceil(take.end * FPS);

function camAt(t: number): Cam {
  let cam: Cam = { cx: 0.5, cy: 0.5, s: 1 };
  for (const k of take.camera) {
    if (t < k.t) break;
    const p = ease(Math.min(1, (t - k.t) / MOVE));
    const s = Math.min(k.s, MAX_ZOOM);
    cam = { cx: cam.cx + (k.cx - cam.cx) * p, cy: cam.cy + (k.cy - cam.cy) * p, s: cam.s + (s - cam.s) * p };
  }
  return cam;
}

function transform(cam: Cam) {
  const sw = WIN_W * cam.s;
  const sh = WIN_H * cam.s;
  const tx = Math.min(0, Math.max(WIN_W - sw, WIN_W / 2 - cam.cx * sw));
  const ty = Math.min(0, Math.max(WIN_H - sh, WIN_H / 2 - cam.cy * sh));
  return `translate(${tx}px, ${ty}px) scale(${cam.s})`;
}

export const OneTake: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const cam = camAt(t);

  const caps = take.captions;
  const idx = caps.reduce((acc, c, i) => (t >= c.t ? i : acc), 0);
  const cap = caps[idx];
  let titleIdx = idx;
  while (titleIdx > 0 && caps[titleIdx - 1].title === cap.title) titleIdx--;
  const fade = (start: number, endAt?: number) => {
    const inn = interpolate(t - start, [0, 0.45], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const out = endAt === undefined ? 1 : interpolate(endAt - t, [0, 0.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    return Math.min(inn, out);
  };
  const next = caps[idx + 1];
  const titleChanges = next && next.title !== cap.title;
  const titleIn = fade(caps[titleIdx].t, titleChanges ? next.t : undefined);
  const bodyIn = fade(cap.t, next ? next.t : undefined);

  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 30%, ${C.bg} 0%, ${C.bg2} 100%)` }}>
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
        <div style={{ height: BAR, background: "#e9e1d5", display: "flex", alignItems: "center", padding: "0 14px", gap: 8 }}>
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
              background: C.paper,
              fontFamily: body,
              fontSize: 13,
              color: "#6b625a",
              display: "flex",
              alignItems: "center",
              paddingLeft: 12,
            }}
          >
            localhost:8501
          </div>
        </div>
        <div style={{ position: "relative", width: WIN_W, height: WIN_H, overflow: "hidden" }}>
          <div style={{ position: "absolute", width: WIN_W, height: WIN_H, transformOrigin: "0 0", transform: transform(cam) }}>
            <Sequence name="Recording" durationInFrames={TAKE_FRAMES}>
              <Video src={staticFile("take.mp4")} muted style={{ width: WIN_W, height: WIN_H }} />
            </Sequence>
          </div>
        </div>
      </div>

      {cap.title ? (
        <div
          style={{
            position: "absolute",
            left: WIN_X,
            width: WIN_W,
            top: WIN_Y + WIN_H + BAR + 26,
          }}
        >
          <div
            style={{
              fontFamily: heading,
              fontWeight: 700,
              fontSize: 44,
              color: C.light,
              lineHeight: 1.15,
              opacity: titleIn,
              transform: `translateY(${(1 - titleIn) * 12}px)`,
            }}
          >
            {cap.title}
          </div>
          <div style={{ fontFamily: body, fontSize: 27, color: C.muted, marginTop: 6, lineHeight: 1.35, opacity: bodyIn }}>
            {cap.body}
          </div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
