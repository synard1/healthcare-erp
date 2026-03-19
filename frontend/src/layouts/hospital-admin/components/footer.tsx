import { Link } from 'react-router-dom';

export function Footer() {
  return (
    <footer className="footer py-5 px-6 border-t border-border">
      <div className="flex flex-col lg:flex-row items-center justify-between gap-2.5 text-sm text-muted-foreground">
        <div className="flex items-center gap-1">
          <span>&copy; 2024 RS Harapan Kita</span>
        </div>
        <div className="flex items-center gap-3">
          <Link to="#" className="hover:text-foreground transition-colors">
            Privacy
          </Link>
          <Link to="#" className="hover:text-foreground transition-colors">
            Terms
          </Link>
          <Link to="#" className="hover:text-foreground transition-colors">
            Contact
          </Link>
        </div>
      </div>
    </footer>
  );
}
