import { NavIndicator } from "./NavIndicator";
import { NavLinkItem } from "./NavLinkItem";
import { NAV_ITEMS } from "./navItems";

/** Mobile bar: 64px + safe-area inset, hidden from 1024px up (docs/13:38). */
export function BottomNav({ pendingCount }: { pendingCount: number }) {
  return (
    <nav
      aria-label="Primary"
      className="fixed inset-x-0 bottom-0 z-(--z-sticky-nav) flex gap-2 border-t border-subtle bg-card px-2 pb-[env(safe-area-inset-bottom)] lg:hidden"
      style={{ height: "calc(var(--bottom-nav-height) + env(safe-area-inset-bottom))" }}
    >
      <NavIndicator axis="x" inset={6} />
      {NAV_ITEMS.map((item) => (
        <NavLinkItem key={item.to} item={item} pendingCount={pendingCount} layout="bottom" />
      ))}
    </nav>
  );
}
