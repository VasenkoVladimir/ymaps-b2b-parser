import { NavLink } from "react-router-dom";
import { PropsWithChildren } from "react";

const navItems = [
  { to: "/jobs", label: "Jobs" },
  { to: "/jobs/new", label: "New Job" },
  { to: "/organizations", label: "Organizations" },
  { to: "/settings", label: "Settings" },
  { to: "/exports", label: "Exports" },
];

export function AppShell({ children }: PropsWithChildren) {
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand__eyebrow">scraper-first</div>
          <div className="brand__title">Yandex Maps Scraper</div>
        </div>
        <nav className="nav">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              className={({ isActive }) => `nav__link ${isActive ? "nav__link--active" : ""}`}
              to={item.to}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="content">{children}</main>
    </div>
  );
}

