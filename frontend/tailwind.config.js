/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ivory: {
          50: '#FDFCFA',
          100: '#FAF8F4',
          200: '#F2EEE6',
          300: '#E8E3D9',
        },
        ink: {
          950: '#0D181E',
          900: '#13222A',
          700: '#2E404A',
          500: '#5C676D',
          400: '#828E94',
        },
        tealbrand: {
          900: '#0A3E3E',
          800: '#0B4D4D',
          700: '#0F5C5C',
          600: '#147272',
          100: '#E6F2F0',
          50: '#F1F8F7',
        },
      },
      fontFamily: {
        serif: ['Newsreader', 'Georgia', 'serif'],
        sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(19,34,42,0.04), 0 4px 16px rgba(19,34,42,0.03)',
        elevated: '0 10px 30px rgba(19,34,42,0.08)',
      },
    },
  },
  plugins: [],
};
