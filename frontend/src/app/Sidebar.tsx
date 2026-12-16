import { Link } from "react-router-dom";

import { BrandMark } from "./BrandMark";
import { NavIndicator } from "./NavIndicator";
import { NavLinkItem } from "./NavLinkItem";
import { NAV_ITEMS } from "./navItems";

/** Desktop sidebar: fixed 240px from 1024px up, carrying the brand mark. */
export function Sidebar({ pendingCount }: { pendingCount: number }) {
  return (
    <nav
      aria-label="Sidebar"
      className="relative hidden w-60 shrink-0 flex-col gap-2 border-r border-subtle bg-card p-4 lg:flex"
    >
      <Link to="/explore" className="pressable mb-6 flex min-h-12 items-center gap-3 rounded-card px-1">
        <BrandMark size={32} />
        <span className="font-display text-2xl font-semibold tracking-[-0.01em]">Quipu</span>
      </Link>
      <NavIndicator axis="y" />
      {NAV_ITEMS.map((item) => (
        <NavLinkItem key={item.to} item={item} pendingCount={pendingCount} layout="side" />
      ))}
    </nav>
  );
}
