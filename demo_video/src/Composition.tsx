// AI-generated (Claude Code, Claude Opus 5.5), 2026-11-28.
// Demo video of the BTO decision support app. Every screenshot is a real capture of the running app
// (capture/capture.py, 2026-11-28, app at commit f4fedb7); caption figures are copied from those screenshots.
import React from "react";
import { Composition } from "remotion";
import { TransitionSeries, linearTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { Intro, Outro } from "./Cards";
import { Beat, Shot } from "./Shot";
import { OneTake, TAKE_FRAMES } from "./OneTake";
import { FPS, H, W } from "./theme";

type Scene = { name: string; dur: number; step?: string; beats?: Beat[]; card?: "intro" | "outro" };

const S = (sec: number) => Math.round(sec * FPS);
const T = 15; // transition length (frames)

const SCENES: Scene[] = [
  { name: "Intro", dur: S(6), card: "intro" },
  {
    name: "Overview", dur: S(6), step: "1",
    beats: [{ at: 0, src: "s01_overview.png", cx: 0, cy: 0, s: 1.03,
      title: "One page: your household on the left, the answer on the right",
      body: "Runs locally with Streamlit. Built on HDB's resale records and the November 2026 BTO launch." }],
  },
  {
    name: "Persona", dur: S(6), step: "2",
    beats: [{ at: 0, src: "s02_persona.png", cx: 0.12, cy: 0.25, s: 2.1, hl: [0.0117, 0.1375, 0.1523, 0.16],
      title: "Start from a persona",
      body: "Two illustrative households: P1, a long-term BTO buyer, and P2, a budget-focused resale buyer." }],
  },
  {
    name: "Inputs", dur: S(6.5), step: "3",
    beats: [{ at: 0, src: "s03_where.png", cx: 0.12, cy: 0.36, s: 1.55, hl: [0.0117, 0.0683, 0.1523, 0.5411],
      title: "Change any input and set your must-haves",
      body: "Income, savings, flat size, town, when you need to move in, and how much lease must be left." }],
  },
  {
    name: "Recommendation", dur: S(7), step: "4",
    beats: [{ at: 0, src: "s04_reco.png", cx: 0.587, cy: 0.2, s: 1.27, hl: [0.2227, 0.0664, 0.7305, 0.2825],
      title: "One clear recommendation",
      body: "For P1: Sembawang BTO, the only option meeting every must-have. About $403,000; $50,750 cash needed." }],
  },
  {
    name: "Explain", dur: S(8), step: "5",
    beats: [{ at: 0, src: "s04b_explain.png", cx: 0.587, cy: 0.5, s: 1.28, hl: [0.2227, 0.3, 0.7305, 0.4],
      title: "Ask the AI to explain the result",
      body: "Claude Haiku 4.5 (via OpenRouter) calls the same tools and only explains; a guardrail checks every number." }],
  },
  {
    name: "Compare", dur: S(7), step: "6",
    beats: [{ at: 0, src: "s07_compare_chart.png", cx: 0.587, cy: 0.38, s: 1.25, hl: [0.2227, 0.1842, 0.7305, 0.3778],
      title: "Compare options: why each one scored as it did",
      body: "Bars add up to each option's score. Grey options fail a must-have, so they rank below the rest." }],
  },
  {
    name: "Must-haves", dur: S(6.5), step: "7",
    beats: [{ at: 0, src: "s08_compare_tables.png", cx: 0.587, cy: 0.27, s: 1.3, hl: [0.2227, 0.27, 0.7305, 0.235],
      title: "Every failed must-have comes with a reason",
      body: "Followed by links to the official HDB and CPF tools for checking your own eligibility and loan." }],
  },
  {
    name: "Details", dur: S(7), step: "8",
    beats: [{ at: 0, src: "s09_details.png", cx: 0.587, cy: 0.41, s: 1.3, hl: [0.2227, 0.2822, 0.7305, 0.2594],
      title: "Details: the full working for each option",
      body: "Price basis, number of comparable sales, confidence, grants, loan and monthly payment." }],
  },
  {
    name: "3D map", dur: S(11), step: "9",
    beats: [
      { at: 0, src: "s10_map_both.png", cx: 0.587, cy: 0.54, s: 1.25,
        title: "3D map: where each price estimate comes from",
        body: "Both BTO sites in context. The map is for display only; it does not change any score." },
      { at: S(4), src: "s11_map_sembawang.png", cx: 0.587, cy: 0.54, s: 1.25,
        title: "Orange blocks are the resales behind the BTO price",
        body: "Sembawang Anchor: 236 resales in 69 blocks set the 4-room estimate." },
      { at: S(7.5), src: "s12_map_bayshore.png", cx: 0.587, cy: 0.54, s: 1.25,
        title: "Orange blocks are the resales behind the BTO price",
        body: "Bayshore Oasis: 52 resales in 7 blocks on nearby streets set the 4-room estimate." },
    ],
  },
  {
    name: "What-if", dur: S(9), step: "10",
    beats: [
      { at: 0, src: "s13_lease_menu.png", cx: 0.12, cy: 0.58, s: 1.9, hl: [0.0217, 0.4494, 0.1323, 0.2865],
        title: "What if P1 accepts an older flat?",
        body: "Relax the lease must-have from 95 years to 80 years." },
      { at: S(4), src: "s14_lease80_reco.png", cx: 0.587, cy: 0.2, s: 1.27, hl: [0.2227, 0.0664, 0.7305, 0.2825],
        title: "The ranking updates at once",
        body: "Three options now pass, and buying resale in Sembawang now ranks first." },
    ],
  },
  {
    name: "P2", dur: S(7), step: "11",
    beats: [{ at: 0, src: "s15_p2_reco.png", cx: 0.587, cy: 0.24, s: 1.27, hl: [0.2227, 0.0664, 0.7305, 0.3597],
      title: "A different household, a different answer",
      body: "P2 gets Bedok resale now, with a warning that the short lease limits CPF use." }],
  },
  {
    name: "FAQ", dur: S(7), step: "12",
    beats: [{ at: 0, src: "s06_faq.png", cx: 0.587, cy: 0.33, s: 1.3, hl: [0.2327, 0.2219, 0.7105, 0.1561],
      title: "More: launch notes, an FAQ, and sensitivity",
      body: "Held out one launch at a time, the price estimate fell inside HDB's range for 47 of 54 4-room projects." }],
  },
  { name: "Outro", dur: S(9), card: "outro" },
];

export const TOTAL = SCENES.reduce((a, s) => a + s.dur, 0) - T * (SCENES.length - 1);

export const DemoVideo: React.FC = () => (
  <TransitionSeries>
    {SCENES.flatMap((sc, i) => {
      const seq = (
        <TransitionSeries.Sequence key={sc.name} name={sc.name} durationInFrames={sc.dur}>
          {sc.card === "intro" ? <Intro /> : sc.card === "outro" ? <Outro /> : <Shot beats={sc.beats!} step={sc.step!} />}
        </TransitionSeries.Sequence>
      );
      return i === 0
        ? [seq]
        : [<TransitionSeries.Transition key={`t${i}`} presentation={fade()} timing={linearTiming({ durationInFrames: T })} />, seq];
    })}
  </TransitionSeries>
);

// Main version (user request 2026-11-28): one continuous recording with a visible mouse, between the title
// and closing cards. "BtoDemoStills" is the earlier version built from still screenshots.
const INTRO = S(6);
const OUTRO = S(9);
const ONE_TAKE_TOTAL = INTRO + TAKE_FRAMES + OUTRO - 2 * T;

export const OneTakeVideo: React.FC = () => (
  <TransitionSeries>
    <TransitionSeries.Sequence name="Intro" durationInFrames={INTRO}>
      <Intro />
    </TransitionSeries.Sequence>
    <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: T })} />
    <TransitionSeries.Sequence name="One take" durationInFrames={TAKE_FRAMES}>
      <OneTake />
    </TransitionSeries.Sequence>
    <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: T })} />
    <TransitionSeries.Sequence name="Outro" durationInFrames={OUTRO}>
      <Outro />
    </TransitionSeries.Sequence>
  </TransitionSeries>
);

export const MyComposition = () => (
  <>
    <Composition id="BtoDemo" component={OneTakeVideo} durationInFrames={ONE_TAKE_TOTAL} fps={FPS} width={W} height={H} />
    <Composition id="BtoDemoStills" component={DemoVideo} durationInFrames={TOTAL} fps={FPS} width={W} height={H} />
  </>
);
