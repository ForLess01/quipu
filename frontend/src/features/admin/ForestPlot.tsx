interface Props {
  delta: number;
  lo: number;
  hi: number;
}

/** Bootstrap 95% CI forest plot: one estimate, its interval and the zero line. */
export function ForestPlot({ delta, lo, hi }: Props) {
  const extent = Math.max(1, Math.abs(lo), Math.abs(hi), Math.abs(delta)) * 1.2;
  const x = (v: number) => 150 + (v / extent) * 130;
  const label = `Bootstrap 95% CI: difference ${delta} pp, interval ${lo} to ${hi} pp`;
  return (
    <svg role="img" aria-label={label} viewBox="0 0 300 70" className="h-auto w-full max-w-full">
      <line x1={x(0)} x2={x(0)} y1={8} y2={48} stroke="var(--text-muted)" strokeDasharray="4 3" />
      <line x1={x(lo)} x2={x(hi)} y1={28} y2={28} stroke="var(--brand-primary)" strokeWidth={3} />
      <line x1={x(lo)} x2={x(lo)} y1={20} y2={36} stroke="var(--brand-primary)" strokeWidth={3} />
      <line x1={x(hi)} x2={x(hi)} y1={20} y2={36} stroke="var(--brand-primary)" strokeWidth={3} />
      <rect x={x(delta) - 5} y={23} width={10} height={10} fill="var(--brand-primary)" />
      <text x={x(0)} y={64} textAnchor="middle" fontSize={10} fill="var(--text-muted)">
        0 pp
      </text>
      <text x={x(lo)} y={64} textAnchor="middle" fontSize={10} fill="var(--text-muted)">
        {lo}
      </text>
      <text x={x(hi)} y={64} textAnchor="middle" fontSize={10} fill="var(--text-muted)">
        {hi}
      </text>
    </svg>
  );
}
