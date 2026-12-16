import type { CSSProperties, ReactNode } from "react";

type Size = "sm" | "md" | "lg";

const PX: Record<Size, number> = { sm: 28, md: 44, lg: 64 };

/** Pendant cords: x position, end of the cord and the heights of its knots (quipu number). */
const CORDS = [
  { n: 1, x: 18, end: 50, knots: [24, 34] },
  { n: 2, x: 32, end: 56, knots: [30] },
  { n: 3, x: 46, end: 46, knots: [22, 30, 38] },
] as const;

const CORD_GAP_MS = 110;

/** Delay of every cord and knot so they tie on one after another across the three cords. */
function schedule() {
  let t = 0;
  return CORDS.map((cord) => {
    const cordDelay = t;
    t += CORD_GAP_MS + 30;
    const knots = cord.knots.map((y) => {
      const knot = { y, delay: t };
      t += CORD_GAP_MS;
      return knot;
    });
    return { ...cord, delay: cordDelay, knots };
  });
}

const TIMELINE = schedule();

const delay = (ms: number) => ({ "--d": `${ms}ms` }) as CSSProperties;

/**
 * The brand loading motif: a main cord with three pendant cords (sapphire, teal, gold) whose
 * knots tie on in sequence, in an indeterminate loop. Decorative only; the text says what loads.
 */
export function QuipuKnots({ size = "md", className = "" }: { size?: Size; className?: string }) {
  const px = PX[size];
  return (
    <svg
      data-quipu-loader=""
      aria-hidden="true"
      focusable="false"
      viewBox="0 0 64 64"
      width={px}
      height={px}
      fill="none"
      strokeLinecap="round"
      className={`quipu-loader ${className}`.trim()}
    >
      <path className="q-main" d="M8 12H56" strokeWidth={2.5} />
      {TIMELINE.map((cord) => (
        <g key={cord.n}>
          <path
            className={`q-cord q-cord-${cord.n}`}
            d={`M${cord.x} 12V${cord.end}`}
            pathLength={1}
            strokeWidth={2.5}
            style={delay(cord.delay)}
          />
          {cord.knots.map((knot) => (
            <rect
              key={knot.y}
              className={`q-knot q-knot-${cord.n}`}
              x={cord.x - 4}
              y={knot.y - 2.5}
              width={8}
              height={5}
              rx={2.5}
              style={delay(knot.delay)}
            />
          ))}
        </g>
      ))}
    </svg>
  );
}

interface Props {
  /** What is loading, shown as visible text and announced politely. */
  label: string;
  size?: Size;
  /** Optional honest detail lines (e.g. which sources are being asked). */
  children?: ReactNode;
  className?: string;
}

/** Standalone loading status: the quipu motif next to its visible label. */
export function QuipuLoader({ label, size = "md", children, className = "" }: Props) {
  return (
    <div role="status" aria-live="polite" className={`flex min-w-0 items-start gap-4 ${className}`.trim()}>
      <QuipuKnots size={size} />
      <div className="flex min-w-0 flex-col gap-1">
        <span className="min-w-0 break-words font-semibold">{label}</span>
        {children}
      </div>
    </div>
  );
}
