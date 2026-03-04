/**
 * CreteXtract logo – document with table grid (data extraction).
 * Uses sidebar theme colors; pass className for size.
 */
export function CreteXtractLogo({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden
    >
      {/* Document */}
      <path
        d="M8 4a2 2 0 0 1 2-2h14l8 8v22a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2V4z"
        className="fill-sidebar-primary"
        fillOpacity={0.2}
      />
      <path
        d="M22 2v8h8"
        className="stroke-sidebar-primary"
        strokeWidth={1.5}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Table grid */}
      <path
        d="M12 14h16M12 18h16M12 22h16M12 26h12"
        className="stroke-sidebar-primary"
        strokeWidth={1.25}
        strokeLinecap="round"
      />
      <path
        d="M12 14v14M20 14v14M28 14v14"
        className="stroke-sidebar-primary"
        strokeWidth={1.25}
        strokeLinecap="round"
      />
    </svg>
  );
}
