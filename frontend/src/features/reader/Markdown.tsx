import { WifiOff } from "lucide-react";
import type { ReactNode } from "react";

/** Called when the reader taps an inline link: links never open directly from saved content. */
export type OnContentLink = (url: string, label: string) => void;

/**
 * Inline: **bold** and [text](http(s) url). Everything else is plain text; nothing is injected as HTML.
 * Links render as buttons labelled `Requires Internet` that hand the URL to `onLink` (docs/13:103).
 */
function inline(text: string, onLink?: OnContentLink): ReactNode[] {
  const out: ReactNode[] = [];
  const re = /\*\*([^*]+)\*\*|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g;
  let last = 0;
  let key = 0;
  for (const m of text.matchAll(re)) {
    if (m.index > last) out.push(text.slice(last, m.index));
    if (m[1] !== undefined) out.push(<strong key={key++}>{m[1]}</strong>);
    else
      out.push(
        <button
          key={key++}
          type="button"
          onClick={() => onLink?.(m[3], m[2])}
          className="inline-flex min-h-12 items-center gap-1 text-left text-brand underline"
        >
          <span className="break-words">{m[2]}</span>
          <span className="inline-flex items-center gap-1 text-xs text-muted no-underline">
            <WifiOff aria-hidden="true" size={12} />
            Requires Internet
          </span>
        </button>,
      );
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

/** Small, safe Markdown subset: headings, bullet lists, paragraphs. */
export function Markdown({ source, onLink }: { source: string; onLink?: OnContentLink }) {
  const blocks = source.replace(/\r\n/g, "\n").split(/\n{2,}/);
  return (
    <>
      {blocks.map((block, i) => {
        const lines = block.split("\n").filter((l) => l.trim() !== "");
        if (lines.length === 0) return null;
        const heading = /^(#{1,3})\s+(.*)$/.exec(lines[0]);
        if (heading && lines.length === 1) {
          const level = heading[1].length;
          const cls = "mt-4 font-semibold break-words";
          if (level === 1) return <h3 key={i} className={`${cls} text-xl`}>{inline(heading[2], onLink)}</h3>;
          if (level === 2) return <h4 key={i} className={`${cls} text-lg`}>{inline(heading[2], onLink)}</h4>;
          return <h5 key={i} className={cls}>{inline(heading[2], onLink)}</h5>;
        }
        if (lines.every((l) => /^[-*]\s+/.test(l))) {
          return (
            <ul key={i} className="list-disc pl-6">
              {lines.map((l, j) => (
                <li key={j} className="break-words">{inline(l.replace(/^[-*]\s+/, ""), onLink)}</li>
              ))}
            </ul>
          );
        }
        return (
          <p key={i} className="break-words">
            {inline(lines.join(" "), onLink)}
          </p>
        );
      })}
    </>
  );
}
