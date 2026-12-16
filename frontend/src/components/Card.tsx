import type { HTMLAttributes } from "react";

export function Card({ className = "", ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={`flex min-w-0 flex-col gap-3 rounded-card border border-subtle bg-card p-4 ${className}`}
      {...rest}
    />
  );
}
