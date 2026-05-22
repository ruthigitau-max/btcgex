/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        signal: {
          green: '#00ffad',
          red: '#ff3e3e',
          orange: '#ff9f1c',
          blue: '#00b4d8',
          gold: '#ffd60a',
          cyan: '#00ccff',
        },
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'Courier New', 'monospace'],
      },
    },
  },
  plugins: [],
}
