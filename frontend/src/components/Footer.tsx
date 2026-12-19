import { Link } from "react-router-dom";

export function Footer() {
  return (
    <footer className="flex items-center justify-center gap-5 px-4 py-6 text-caption text-fg-muted">
      <Link to="/faq" className="hover:text-fg">FAQ</Link>
      <Link to="/terms" className="hover:text-fg">Terms</Link>
      <Link to="/privacy" className="hover:text-fg">Privacy</Link>
      <span>&copy; {new Date().getFullYear()} zbid</span>
    </footer>
  );
}
