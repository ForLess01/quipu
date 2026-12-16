/** Quipu #10 mark; the light/dark variant follows the active theme (`.brand-mark-*`). */
export function BrandMark({ size }: { size: number }) {
  return (
    <>
      <img src="/quipu-mark-light.svg" alt="" width={size} height={size} className="brand-mark-light shrink-0" />
      <img src="/quipu-mark-dark.svg" alt="" width={size} height={size} className="brand-mark-dark shrink-0" />
    </>
  );
}
