import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <section>
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="mt-2 text-muted">This page does not exist.</p>
      <Link to="/explore" className="mt-4 inline-flex min-h-12 items-center font-medium text-brand underline">
        Back to Explore
      </Link>
    </section>
  );
}
