export default function Brand() {
  return (
    <a className="brand" href="/" aria-label="Raahat home">
      <svg
        width="39"
        height="39"
        viewBox="0 0 40 40"
        fill="none"
        stroke="var(--gold)"
        strokeWidth="3.6"
        strokeLinejoin="round"
        strokeLinecap="round"
      >
        <path d="M3 18 20 4l17 14M7 21v10q0 4 4 4h18q4 0 4-4V21" />
        <path
          fill="var(--gold)"
          stroke="none"
          d="M20 30C5 20 17 13 20 19c4-6 15 1 0 11"
        />
      </svg>
      Raahat
    </a>
  );
}
