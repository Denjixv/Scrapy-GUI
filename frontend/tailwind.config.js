/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        border: "hsl(220 13% 18%)",
        background: "hsl(222 14% 9%)",
        foreground: "hsl(210 20% 96%)",
        muted: "hsl(220 10% 46%)",
        accent: {
          DEFAULT: "#00A651",
          foreground: "hsl(0 0% 100%)",
        },
        card: "hsl(222 14% 11%)",
      },
      fontFamily: {
        sans: ["InterVariable", "Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};
