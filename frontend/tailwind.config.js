/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        brand: {
          50: '#f0f4ff',
          100: '#e0eaff',
          200: '#c7d7fe',
          300: '#a5bcfc',
          400: '#8196f8',
          500: '#6172f3',
          600: '#4a52e8',
          700: '#3b3fce',
          800: '#3136a7',
          900: '#2d3285',
          950: '#1c1e57',
        },
        slate: {
          750: '#273348',
          850: '#1a2234',
          950: '#0d1525',
        },
      },
      boxShadow: {
        'card': '0 1px 3px 0 rgba(0,0,0,.1), 0 1px 2px -1px rgba(0,0,0,.1)',
        'card-hover': '0 4px 6px -1px rgba(0,0,0,.1), 0 2px 4px -2px rgba(0,0,0,.1)',
        'sidebar': '1px 0 0 0 rgba(0,0,0,.08)',
      },
    },
  },
  plugins: [],
}
