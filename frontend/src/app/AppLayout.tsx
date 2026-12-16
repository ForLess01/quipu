import { Outlet, useLocation } from "react-router-dom";

import { BottomNav } from "./BottomNav";
import { BrandMark } from "./BrandMark";
import { ConnectivityStatus } from "./ConnectivityStatus";
import { Sidebar } from "./Sidebar";

/** First path segment: the content column re-enters only when the student changes section. */
function sectionOf(pathname: string): string {
  return pathname.split("/")[1] ?? "";
}

export function AppLayout({ pendingCount }: { pendingCount: number }) {
  const { pathname } = useLocation();
  return (
    <div className="flex h-dvh bg-canvas text-primary">
      <Sidebar pendingCount={pendingCount} />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex min-h-14 items-center justify-between gap-3 border-b border-subtle px-4 lg:px-10">
          <span className="flex min-w-0 items-center gap-2 lg:hidden">
            <BrandMark size={28} />
            <span className="font-display text-xl font-semibold tracking-[-0.01em]">Quipu</span>
          </span>
          <span className="hidden lg:block" />
          <ConnectivityStatus />
        </header>
        <main className="min-w-0 flex-1 overflow-y-auto">
          <div
            key={sectionOf(pathname)}
            className="route-enter mx-auto w-full min-w-0 max-w-6xl px-4 pt-6 pb-[calc(var(--bottom-nav-height)+env(safe-area-inset-bottom)+var(--space-6))] sm:px-6 lg:px-10 lg:pt-10 lg:pb-16"
          >
            <Outlet />
          </div>
        </main>
      </div>
      <BottomNav pendingCount={pendingCount} />
    </div>
  );
}
