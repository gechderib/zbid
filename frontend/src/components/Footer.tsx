import { Link } from "react-router-dom";

export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-4xl flex-col gap-3 px-4 py-6 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between">
        <p>&copy; {new Date().getFullYear()} zbid.et</p>
        <nav className="flex flex-wrap gap-4">
          <Link to="/faq" className="hover:text-slate-900">
            FAQ
          </Link>
          <Link to="/terms" className="hover:text-slate-900">
            Terms
          </Link>
          <Link to="/privacy" className="hover:text-slate-900">
            Privacy
          </Link>
        </nav>
      </div>
    </footer>
  );
}
