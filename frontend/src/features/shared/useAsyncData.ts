import { useCallback, useEffect, useRef, useState } from "react";

export type AsyncState<T> =
  | { status: "loading" }
  | { status: "ready"; data: T }
  | { status: "error"; error: unknown };

/** Runs `load` on mount and whenever `reload` is called; ignores stale results. */
export function useAsyncData<T>(load: () => Promise<T>, deps: readonly unknown[]) {
  const [state, setState] = useState<AsyncState<T>>({ status: "loading" });
  const token = useRef(0);
  const loadRef = useRef(load);
  loadRef.current = load;

  const run = useCallback((showLoading: boolean) => {
    const mine = ++token.current;
    if (showLoading) setState({ status: "loading" });
    loadRef.current().then(
      (data) => {
        if (mine === token.current) setState({ status: "ready", data });
      },
      (error: unknown) => {
        if (mine === token.current) setState({ status: "error", error });
      },
    );
  }, []);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    run(true);
    return () => {
      token.current += 1;
    };
  }, deps);

  return { state, reload: () => run(false) };
}
