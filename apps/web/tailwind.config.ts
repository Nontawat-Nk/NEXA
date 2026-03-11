import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
    "../../packages/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#06131f",
        panel: "#0b1f31",
        border: "rgba(145, 170, 194, 0.12)",
        ink: "#d9e6f2",
        muted: "#90a7bb",
        bull: "#2dd4bf",
        risk: "#fb7185",
        watch: "#f59e0b",
        neutral: "#60a5fa",
      },
      fontFamily: {
        sans: ["var(--font-space-grotesk)", "sans-serif"],
        mono: ["var(--font-ibm-plex-mono)", "monospace"],
      },
      boxShadow: {
        panel: "0 22px 70px rgba(2, 10, 18, 0.42)",
      },
      backgroundImage: {
        grid: "linear-gradient(rgba(111, 151, 185, 0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(111, 151, 185, 0.08) 1px, transparent 1px)",
      },
    },
  },
  plugins: [],
};

export default config;

