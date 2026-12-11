/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        midnight: {
          950: "#080b14",
          900: "#0d1220",
          800: "#141b2d",
          700: "#1d2740",
        },
        ember: {
          400: "#ffb35c",
          500: "#ff9a3c",
          600: "#f2742c",
        },
        coral: {
          400: "#ff7a70",
          500: "#f55f55",
        },
      },
      fontFamily: {
        display: ["'Space Grotesk'", "system-ui", "sans-serif"],
        body: ["'Inter'", "system-ui", "sans-serif"],
      },
      boxShadow: {
        glow: "0 20px 60px -20px rgba(255, 154, 60, 0.45)",
      },
    },
  },
  plugins: [],
};
