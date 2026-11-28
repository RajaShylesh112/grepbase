/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        sb: {
          bg: "#121212",
          surface: "#171717",
          "surface-2": "#1f1f1f",
          border: "#2e2e2e",
          brand: "#3ecf8e",
          "brand-solid": "#006239",
          "brand-muted": "#24b47e",
          text: "#f2f2f2",
          muted: "#898989",
        },
      },
      fontFamily: {
        sans: [
          "Inter",
          "system-ui",
          "-apple-system",
          "Helvetica Neue",
          "Helvetica",
          "Arial",
          "sans-serif",
        ],
        mono: [
          "JetBrains Mono",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "Monaco",
          "Consolas",
          "monospace",
        ],
      },
    },
  },
  plugins: [],
};
