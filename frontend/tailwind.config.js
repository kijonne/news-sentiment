/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f0f9ff',
          100: '#e0f2fe',
          200: '#bae6fd',
          300: '#7dd3fc',
          400: '#38bdf8',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
          800: '#075985',
          900: '#0c4a6e',
        },
        sentiment: {
          positive: '#22C55E',
          positiveLight: '#4ADE80',
          positiveBg: '#0D2A1C',
          positiveBorder: '#166534',
          negative: '#EF4444',
          negativeLight: '#F87171',
          negativeBg: '#2A1217',
          negativeBorder: '#7F1D1D',
          neutral: '#94A3B8',
          neutralBg: '#1E293B',
          neutralBorder: '#334155',
        },
        mood: {
          bg: '#0B1120',
          bgSecondary: '#0F172A',
          sidebar: '#0A1020',
          header: '#0D1424',
          card: '#111C2E',
          cardHover: '#162338',
          cardActive: '#182A43',
          border: '#24344D',
          borderSubtle: '#1B2940',
          textPrimary: '#F8FAFC',
          textSecondary: '#94A3B8',
          textMuted: '#64748B',
        }
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}