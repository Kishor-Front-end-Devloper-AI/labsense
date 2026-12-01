export function LabSenseLogo({ size = 28, light = false }: { size?: number; light?: boolean }) {
  const frameStroke = light ? "#F2EBDD" : "#2B1935";
  const accentStroke = "#C2A46D";
  const coreFill = "#7D9A87";

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <rect x="2.5" y="2.5" width="31" height="31" rx="4" stroke={frameStroke} strokeWidth="1.5" />
      <circle cx="18" cy="18" r="9.5" stroke={accentStroke} strokeWidth="1.4" />
      <path d="M18 6V11.5M18 24.5V30M6 18H11.5M24.5 18H30" stroke={frameStroke} strokeWidth="1.3" />
      <circle cx="18" cy="18" r="3.2" fill={coreFill} />
    </svg>
  );
}
