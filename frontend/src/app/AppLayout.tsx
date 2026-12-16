import { Outlet } from "react-router-dom";

import { BottomNav } from "./BottomNav";
import { ConnectivityStatus } from "./ConnectivityStatus";
import { Sidebar } from "./Sidebar";

export function AppLayout({ pendingCount }: { pendingCount: number }) {
  return (
    <div className="flex h-dvh bg-canvas text-primary">
      <Sidebar pendingCount={pendingCount} />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex min-h-14 items-center justify-between gap-2 border-b border-subtle px-4">
          <span className="text-lg font-semibold lg:hidden">Quipu</span>
          <span className="hidden lg:block" />
          <ConnectivityStatus />
        </header>
        <main
          className="min-w-0 flex-1 overflow-y-auto p-4 pb-[calc(var(--bottom-nav-height)+env(safe-area-inset-bottom)+var(--space-4))] lg:p-8"
        >
          <Outlet />
        </main>
      </div>
      <BottomNav pendingCount={pendingCount} />
    </div>
  );
}
