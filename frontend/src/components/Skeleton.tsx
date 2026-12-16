import type { CSSProperties } from "react";

/**
 * Placeholder block for content that is on its way. Always hidden from assistive technology:
 * the surrounding status region says what is loading. Reduced motion keeps it static.
 */
export function Skeleton({ className = "", style }: { className?: string; style?: CSSProperties }) {
  return <span aria-hidden="true" className={`skeleton ${className}`.trim()} style={style} />;
}
