import { useLayoutEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";

interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

interface Props {
  axis: "x" | "y";
  /** Vertical inset (px) so the pill sits inside tall bottom-bar items. */
  inset?: number;
}

/**
 * Rendered as a direct child of a <nav>; follows its `[data-nav-item][aria-current="page"]` link.
 * One shared pill behind the active destination that glides (transform only) when the route
 * changes. Purely decorative: NavLink keeps `aria-current="page"` and the active text color.
 */
export function NavIndicator({ axis, inset = 0 }: Props) {
  const { pathname } = useLocation();
  // Its own ref, not the parent nav's: a child layout effect runs before parent refs attach.
  const self = useRef<HTMLSpanElement>(null);
  // The last measured rect is kept while hidden, so the pill fades back in where it was.
  const [rect, setRect] = useState<Rect | null>(null);
  const [visible, setVisible] = useState(false);
  // Transitions stay off until the first placement has painted: no slide in from the corner.
  const [instant, setInstant] = useState(true);

  useLayoutEffect(() => {
    const nav = self.current?.parentElement;
    if (!nav) return;
    const measure = () => {
      const active = nav.querySelector<HTMLElement>('[data-nav-item][aria-current="page"]');
      if (!active || active.offsetWidth === 0) {
        setVisible(false);
        return;
      }
      setRect({
        x: active.offsetLeft,
        y: active.offsetTop + inset,
        w: active.offsetWidth,
        h: active.offsetHeight - inset * 2,
      });
      setVisible(true);
    };
    measure();
    let frame = 0;
    if (instant) {
      frame = requestAnimationFrame(() => {
        frame = requestAnimationFrame(() => setInstant(false));
      });
    }
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(measure);
    observer?.observe(nav);
    return () => {
      cancelAnimationFrame(frame);
      observer?.disconnect();
    };
  }, [pathname, inset, instant]);

  return (
    <span
      ref={self}
      aria-hidden="true"
      className="nav-indicator"
      data-axis={axis}
      data-visible={visible && rect ? "true" : "false"}
      data-instant={instant ? "true" : "false"}
      style={
        rect
          ? { width: rect.w, height: rect.h, transform: `translate3d(${rect.x}px, ${rect.y}px, 0)` }
          : undefined
      }
    />
  );
}
