import { Compass, Library, Clock, Settings } from "lucide-react";
import type { LucideIcon } from "lucide-react";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  /** Only Pending carries the queue count badge. */
  showsCount?: boolean;
}

/** Student destinations. `/admin` is deliberately absent (docs/13:39-41). */
export const NAV_ITEMS: readonly NavItem[] = [
  { label: "Explore", to: "/explore", icon: Compass },
  { label: "Library", to: "/library", icon: Library },
  { label: "Pending", to: "/pending", icon: Clock, showsCount: true },
  { label: "Settings", to: "/settings", icon: Settings },
];
