// AI-generated (Claude Code, Claude Opus 5.5), 2026-11-28. Title and closing cards of the demo video.
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { body, C, heading } from "./theme";

const rise = (f: number, start: number, dur = 18) => {
  const t = interpolate(f, [start, start + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return { opacity: t, transform: `translateY(${(1 - t) * 24}px)` };
};

const Backdrop: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill
    style={{
      background: `radial-gradient(ellipse at 30% 20%, ${C.bg} 0%, ${C.bg2} 100%)`,
      padding: "0 200px",
      justifyContent: "center",
    }}
  >
    {children}
  </AbsoluteFill>
);

export const Intro: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <Backdrop>
      <div style={{ ...rise(f, 4), fontFamily: body, fontWeight: 700, fontSize: 28, letterSpacing: 4, color: C.accent }}>
        DEMO · GLBL 5053 TERM PROJECT
      </div>
      <div style={{ ...rise(f, 10), fontFamily: heading, fontWeight: 700, fontSize: 124, color: C.light, marginTop: 18, lineHeight: 1.05 }}>
        🏠 BTO decision support
      </div>
      <div style={{ ...rise(f, 20), fontFamily: body, fontSize: 44, color: C.light, marginTop: 30, maxWidth: 1300, lineHeight: 1.3 }}>
        Does an upcoming BTO project fit your household, or is buying resale now the better choice?
      </div>
      <div
        style={{
          ...rise(f, 34),
          marginTop: 48,
          alignSelf: "flex-start",
          padding: "14px 26px",
          border: `2px solid ${C.border}`,
          borderRadius: 999,
          fontFamily: body,
          fontSize: 28,
          color: C.muted,
        }}
      >
        Market benchmark plus household fit, with BTO prices assumed until HDB publishes them
      </div>
    </Backdrop>
  );
};

const POINTS: [string, string][] = [
  ["A benchmark, not a valuation", "Prices come from what comparable resale flats actually sold for."],
  ["BTO prices are estimates", "Lease-matched resale benchmark less 38%, calibrated on seven past launches."],
  ["The AI only explains", "Claude Haiku 4.5 explains results from deterministic tools; a guardrail checks its figures."],
];

export const Outro: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <Backdrop>
      <div style={{ ...rise(f, 2), fontFamily: heading, fontWeight: 700, fontSize: 78, color: C.light }}>
        What the tool is, and is not
      </div>
      <div style={{ marginTop: 44, display: "flex", flexDirection: "column", gap: 30 }}>
        {POINTS.map(([t, d], i) => (
          <div key={t} style={{ ...rise(f, 12 + i * 10), display: "flex", gap: 26, alignItems: "baseline" }}>
            <div style={{ width: 16, height: 16, borderRadius: 8, background: C.accent, flexShrink: 0, transform: "translateY(-6px)" }} />
            <div>
              <span style={{ fontFamily: body, fontWeight: 700, fontSize: 40, color: C.light }}>{t}. </span>
              <span style={{ fontFamily: body, fontSize: 36, color: C.muted }}>{d}</span>
            </div>
          </div>
        ))}
      </div>
      <div style={{ ...rise(f, 50), marginTop: 56, fontFamily: body, fontSize: 28, color: C.muted }}>
        Data: HDB resale prices (data.gov.sg, frozen 20 Oct 2026) · November 2026 BTO launch · URA Master Plan 2019
      </div>
      <div style={{ ...rise(f, 50), marginTop: 10, fontFamily: body, fontSize: 28, color: C.muted }}>
        For comparison only. Check your own eligibility, grants and loan on the HDB Flat Portal.
      </div>
      <div
        style={{
          ...rise(f, 64),
          marginTop: 56,
          paddingTop: 26,
          borderTop: `2px solid ${C.border}`,
          fontFamily: body,
          fontSize: 28,
          color: C.light,
        }}
      >
        Drafted by Claude Code (Anthropic), based on the direction of Farezuan Bin Zulkifli
      </div>
    </Backdrop>
  );
};
