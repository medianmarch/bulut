/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#060c1a',
          900: '#0b132b',
          800: '#1c2541',
          700: '#273558',
        },
      },
    },
  },
  plugins: [],
}
