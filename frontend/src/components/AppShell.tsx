import { Link, Outlet } from "react-router-dom";

import { strings } from "../copy";
import "./AppShell.css";

export function AppShell() {
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        {strings.skipToContent}
      </a>
      <header className="app-shell__header">
        <div className="app-shell__bar">
          <Link className="app-shell__brand" to="/">
            {strings.appName}
          </Link>
        </div>
      </header>
      <main id="main-content" className="app-shell__main" tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="app-shell__footer">
        <p className="app-shell__note">{strings.privacyNote}</p>
      </footer>
    </div>
  );
}
