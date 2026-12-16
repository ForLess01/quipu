import type { ReactNode } from "react";

interface Props {
  title: string;
  /** One calm line under the title; keep it short and free of jargon. */
  lede?: ReactNode;
}

/** Serif page title (Newsreader) with an optional one-line lede. Renders the page's only h1. */
export function PageHeader({ title, lede }: Props) {
  return (
    <div className="flex min-w-0 flex-col gap-2">
      <h1 className="page-title">{title}</h1>
      {lede && <p className="page-lede">{lede}</p>}
    </div>
  );
}
