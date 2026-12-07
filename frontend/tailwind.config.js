/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: ["class"],
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./hooks/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          orange: "#FC8019",
          "orange-hover": "#E66D0A",
          navy: "#14213D",
          "navy-light": "#1E3056",
          bg: "#F8F9FC",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        display: ["var(--font-poppins)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        soft: "0 4px 20px -2px rgba(20, 33, 61, 0.06)",
        card: "0 10px 30px -5px rgba(20, 33, 61, 0.08)",
      },
    },
  },
  plugins: [],
};
