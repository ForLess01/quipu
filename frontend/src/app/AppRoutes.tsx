import { Navigate, Route, Routes } from "react-router-dom";

import { AdminPage } from "../features/admin/AdminPage";
import { LibraryPage } from "../features/library/LibraryPage";
import { PendingPage } from "../features/pending/PendingPage";
import { PlannerPage } from "../features/planner/PlannerPage";
import { ReaderPage } from "../features/reader/ReaderPage";
import { ExplorePage } from "../features/search/ExplorePage";
import { SettingsPage } from "../features/settings/SettingsPage";
import { AppLayout } from "./AppLayout";
import { NotFoundPage } from "./NotFoundPage";
import { usePendingCount } from "./usePendingCount";

interface Props {
  /** Overrides the Pending badge count; by default it is read from IndexedDB. */
  pendingCount?: number;
}

export function AppRoutes({ pendingCount }: Props) {
  const stored = usePendingCount();
  const count = pendingCount ?? stored;
  return (
    <Routes>
      <Route element={<AppLayout pendingCount={count} />}>
        <Route index element={<Navigate to="/explore" replace />} />
        <Route path="explore" element={<ExplorePage />} />
        <Route path="planner/:queryId" element={<PlannerPage />} />
        <Route path="library" element={<LibraryPage />} />
        <Route path="reader/:packId/:docId" element={<ReaderPage />} />
        <Route path="pending" element={<PendingPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="admin" element={<AdminPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
