/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#030712",
          900: "#060b1e",
          800: "#111c44",
        },
      },
    },
  },
  plugins: [],
};
