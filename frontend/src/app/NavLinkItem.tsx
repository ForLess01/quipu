import { NavLink } from "react-router-dom";

import type { NavItem } from "./navItems";

interface Props {
  item: NavItem;
  pendingCount: number;
  layout: "bottom" | "side";
}

export function NavLinkItem({ item, pendingCount, layout }: Props) {
  const Icon = item.icon;
  const count = item.showsCount ? pendingCount : 0;
  const shape =
    layout === "bottom"
      ? "flex-1 flex-col justify-center gap-1 text-xs"
      : "gap-3 px-4 text-base";
  // The active background is the shared NavIndicator pill that glides between items.

  return (
    <NavLink
      to={item.to}
      data-nav-item=""
      className={({ isActive }) =>
        `pressable relative flex min-h-12 min-w-12 items-center rounded-card font-medium ${shape} ${
          isActive ? "text-brand" : "text-muted hover:text-primary"
        }`
      }
    >
      <span className="relative inline-flex">
        <Icon aria-hidden="true" size={22} />
        {count > 0 && (
          <span
            aria-label={`${count} pending items`}
            className="tabular absolute -top-2 left-3 inline-flex min-h-5 min-w-5 items-center justify-center rounded-badge bg-pending px-1 text-xs font-semibold text-canvas"
          >
            {count}
          </span>
        )}
      </span>
      <span>{item.label}</span>
    </NavLink>
  );
}
