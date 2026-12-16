import { useEffect, useState } from "react";

import { pendingCount } from "../offline";
import { useServices } from "./services";

/** Number of queued Pending items; refreshes whenever the queue changes. */
export function usePendingCount(): number {
  const services = useServices();
  const [count, setCount] = useState(0);

  useEffect(() => {
    let alive = true;
    const refresh = () => {
      services
        .getDb()
        .then((db) => pendingCount(db))
        .then((n) => alive && setCount(n))
        .catch(() => undefined);
    };
    refresh();
    const off = services.onPendingChanged(refresh);
    return () => {
      alive = false;
      off();
    };
  }, [services]);

  return count;
}
