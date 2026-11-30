// AI-generated (Claude Code, Claude Opus 5.5), 2026-11-28. Colours and fonts copied from the app's
// .streamlit/config.toml so the video matches the app.
import { loadFont as loadFraunces } from "@remotion/google-fonts/Fraunces";
import { loadFont as loadNunito } from "@remotion/google-fonts/NunitoSans";

export const heading = loadFraunces("normal", { weights: ["600", "700"], subsets: ["latin"] }).fontFamily;
export const body = loadNunito("normal", { weights: ["400", "600", "700"], subsets: ["latin"] }).fontFamily;

export const C = {
  bg: "#123c3a", // sidebar teal
  bg2: "#0d2f2d",
  paper: "#fffaf3",
  paper2: "#f6ecdf",
  ink: "#2f2a26",
  light: "#f5efe6",
  muted: "#a9c2bd",
  accent: "#fb923c",
  terracotta: "#c2410c",
  teal: "#0f766e",
  border: "#2d6460",
};

export const FPS = 30;
export const W = 1920;
export const H = 1080;
