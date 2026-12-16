import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";

interface State {
  failed: boolean;
}

/** Last-resort boundary so a render crash never leaves a blank screen. */
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  componentDidCatch(_error: Error, _info: ErrorInfo) {
    // Intentionally silent: no error payloads leave the device (privacy S6).
  }

  render() {
    if (this.state.failed) {
      return (
        <div role="alert" className="p-6">
          <h1 className="text-2xl font-semibold">Something went wrong</h1>
          <p className="mt-2 text-muted">Reload the app to continue. Your saved packs are safe on this device.</p>
          <button
            type="button"
            className="mt-4 min-h-12 rounded-card bg-brand px-6 font-medium text-canvas"
            onClick={() => window.location.reload()}
          >
            Reload
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
