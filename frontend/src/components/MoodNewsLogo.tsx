interface MoodNewsLogoProps {
  width?: number | string;
  height?: number | string;
  className?: string;
}

export default function MoodNewsLogo({
  width = 600,
  height = 268,
  className = "",
}: MoodNewsLogoProps) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 600 268"
      width={width}
      height={height}
      className={className}
      style={{ overflow: "visible" }}
    >
      <defs>
        {/* unified gradient across full wordmark: x=35 (M left) → x=460 (News right), userSpaceOnUse so M and text share same color range */}
        <linearGradient id="brand" gradientUnits="userSpaceOnUse" x1="35" y1="0" x2="460" y2="0">
          <stop offset="0" stopColor="#5BE7FF" />
          <stop offset=".48" stopColor="#4F72FF" />
          <stop offset="1" stopColor="#A855F7" />
        </linearGradient>
        <linearGradient id="brandH" gradientUnits="userSpaceOnUse" x1="35" y1="0" x2="460" y2="0">
          <stop offset="0" stopColor="#5BE7FF" />
          <stop offset=".48" stopColor="#4F72FF" />
          <stop offset="1" stopColor="#A855F7" />
        </linearGradient>
        <linearGradient id="spectrumGrad" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#32E6A1" />
          <stop offset=".48" stopColor="#A6AFC0" />
          <stop offset="1" stopColor="#FF526F" />
        </linearGradient>
        <filter id="glow">
          <feGaussianBlur stdDeviation="5" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <filter id="soft">
          <feGaussianBlur stdDeviation="14" />
        </filter>
        <filter id="dotGlow">
          <feGaussianBlur stdDeviation="3" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>

      <g transform="translate(28, 18)">
        {/* ambient glow behind icon */}
        <circle cx="108" cy="118" r="88" fill="#4D7CFF" opacity=".09" filter="url(#soft)">
          <animate attributeName="opacity" values=".06;.15;.06" dur="4s" repeatCount="indefinite" />
        </circle>

        {/* ── Newspaper / document ── */}
        <path
          d="M48 18h92l25 25v108H48z"
          fill="#0B1220"
          stroke="url(#brand)"
          strokeWidth="6"
          strokeLinejoin="round"
        />
        <path d="M140 18v27h25" fill="none" stroke="url(#brand)" strokeWidth="6" />
        <rect x="67" y="52" width="34" height="18" rx="4" fill="#718AC7" />
        <rect x="109" y="52" width="38" height="7" rx="3.5" fill="#718AC7" />
        <rect x="109" y="65" width="31" height="7" rx="3.5" fill="#52699F" />
        <rect x="67" y="86" width="80" height="7" rx="3.5" fill="#52699F" />
        <rect x="67" y="99" width="64" height="7" rx="3.5" fill="#52699F" />

        {/* ── M envelope (the "M" of MoodNews) ── */}
        <path
          d="M35 108 L105 161 L175 108 L175 185 L145 164 L105 193 L65 164 L35 185 Z"
          fill="url(#brand)"
        />
        <path
          d="M35 108 L105 161 L175 108"
          fill="none"
          stroke="#6BE7FF"
          strokeWidth="4"
          opacity=".35"
        />

        {/* ── "oodNews" continuing from the M ── */}
        {/* M spans y=108–193, center=150.5; at font-size 68 cap≈50px → baseline = 150.5 + 25 ≈ 176 */}
        <text
          x="182"
          y="176"
          fontFamily="Inter,Segoe UI,Arial,sans-serif"
          fontSize="68"
          fontWeight="700"
          letterSpacing="-3"
        >
          <tspan fill="url(#brandH)">ood</tspan>
          <tspan fill="#EEF2F8">News</tspan>
        </text>

        {/* ── LIVE badge after "News" ── */}
        {/* "oodNews" at 68px bold ≈ 118 + 158 = 276px wide → ends at x ≈ 458 */}
        <g transform="translate(460, 130)">
          {/* outer pulse ring */}
          <circle cx="6" cy="0" r="9" fill="#FF526F" opacity=".2">
            <animate attributeName="r" values="6;14;6" dur="3.5s" repeatCount="indefinite" calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" keyTimes="0;0.5;1" />
            <animate attributeName="opacity" values=".3;0;.3" dur="3.5s" repeatCount="indefinite" calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" keyTimes="0;0.5;1" />
          </circle>
          {/* inner dot */}
          <circle cx="6" cy="0" r="5" fill="#FF526F" filter="url(#dotGlow)">
            <animate attributeName="r" values="4.5;5.5;4.5" dur="3.5s" repeatCount="indefinite" calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" keyTimes="0;0.5;1" />
            <animate attributeName="opacity" values=".8;1;.8" dur="3.5s" repeatCount="indefinite" calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" keyTimes="0;0.5;1" />
          </circle>
          <text
            x="18"
            y="4"
            fontFamily="Inter,Segoe UI,Arial,sans-serif"
            fontSize="11"
            fontWeight="700"
            letterSpacing="2"
            fill="#FF6A7E"
          >
            LIVE
          </text>
        </g>

        {/* ── Tagline ── */}
        <text
          x="185"
          y="203"
          fontFamily="Inter,Segoe UI,Arial,sans-serif"
          fontSize="14.5"
          fill="#8190AA"
        >
          Новости в реальном времени · AI-анализ тональности
        </text>

        {/* ── Sentiment spectrum bar ── */}
        {/* track */}
        <rect x="35" y="215" width="512" height="5" rx="2.5" fill="#101828" />
        {/* gradient fill */}
        <rect x="35" y="215" width="512" height="5" rx="2.5" fill="url(#spectrumGrad)" opacity=".65" />

        {/* endpoint glows */}
        <circle cx="35" cy="217.5" r="4" fill="#32E6A1" opacity=".6" filter="url(#dotGlow)" />
        <circle cx="547" cy="217.5" r="4" fill="#FF526F" opacity=".6" filter="url(#dotGlow)" />

        {/* animated indicator dot — slides along spectrum */}
        <circle cy="217.5" r="7" opacity=".95" filter="url(#dotGlow)">
          <animate
            attributeName="cx"
            values="35;291;547;291;35"
            dur="9s"
            repeatCount="indefinite"
            calcMode="spline"
            keySplines="0.45 0 0.55 1;0.45 0 0.55 1;0.45 0 0.55 1;0.45 0 0.55 1"
            keyTimes="0;0.25;0.5;0.75;1"
          />
          <animate
            attributeName="fill"
            values="#32E6A1;#A6AFC0;#FF526F;#A6AFC0;#32E6A1"
            dur="9s"
            repeatCount="indefinite"
          />
        </circle>

        {/* labels */}
        <text
          x="35"
          y="234"
          fontFamily="Inter,Segoe UI,Arial,sans-serif"
          fontSize="10"
          fill="#32E6A1"
          opacity=".55"
        >
          Позитивное
        </text>
        <text
          x="547"
          y="234"
          fontFamily="Inter,Segoe UI,Arial,sans-serif"
          fontSize="10"
          fill="#FF526F"
          opacity=".55"
          textAnchor="end"
        >
          Негативное
        </text>
      </g>
    </svg>
  );
}