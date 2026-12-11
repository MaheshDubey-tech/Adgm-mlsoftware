/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        studio: {
          ivory: '#FAF8F4',
          white: '#FFFFFF',
          beige: '#EFECE4',
          border: '#DDD6C7',
          ink: '#111111',
          muted: '#4A463F',
        },
      },
      fontFamily: {
        serif: ['Charter', 'Georgia', 'Times New Roman', 'serif'],
        sans: ['-apple-system', 'BlinkMacSystemFont', 'SF Pro Text', 'Helvetica Neue', 'Arial', 'sans-serif'],
        mono: ['SF Mono', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
}
