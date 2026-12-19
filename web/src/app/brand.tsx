import { useId } from "react";

/* App-icon style mark (apple-design: one simple glyph, clear at small sizes,
   material-like highlight on a continuous-corner tile). Roof over a crescent
   = a night shelter. */
export function Mark({ size = 30 }: { size?: number }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      aria-hidden="true"
      className="mark"
    >
      <defs>
        <linearGradient id={"g" + id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#FFB547" />
          <stop offset="1" stopColor="#FF7A00" />
        </linearGradient>
        <linearGradient id={"h" + id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity="0.32" />
          <stop offset="0.55" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
      </defs>
      {/* continuous-corner (squircle) tile */}
      <path
        d="M18 0H46C58.6 0 64 5.4 64 18V46C64 58.6 58.6 64 46 64H18C5.4 64 0 58.6 0 46V18C0 5.4 5.4 0 18 0Z"
        fill={`url(#g${id})`}
      />
      <path
        d="M18 0H46C58.6 0 64 5.4 64 18V46C64 58.6 58.6 64 46 64H18C5.4 64 0 58.6 0 46V18C0 5.4 5.4 0 18 0Z"
        fill={`url(#h${id})`}
      />
      {/* roof */}
      <path
        d="M15 31.5 32 18l17 13.5"
        fill="none"
        stroke="#fff"
        strokeWidth="5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* crescent moon beneath the roof */}
      <path
        d="M41.2 44.6A9.5 9.5 0 1 1 30.6 32.6A8 8 0 0 0 41.2 44.6Z"
        fill="#fff"
      />
    </svg>
  );
}

export default function Brand() {
  return (
    <a className="brand" href="/" aria-label="Raahat home">
      <Mark />
      <span>Raahat</span>
    </a>
  );
}
