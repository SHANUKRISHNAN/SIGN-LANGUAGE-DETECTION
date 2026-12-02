import { NavLink } from "react-router-dom";
import { Hand, House, Info, BookOpen } from "lucide-react";
import BackendStatus from "./BackendStatus";

const links = [
  { to: "/", label: "Home", icon: House, end: true },
  { to: "/recognition", label: "Recognition", icon: Hand },
  { to: "/signs", label: "Sign reference", icon: BookOpen },
  { to: "/model", label: "Model info", icon: Info },
];

export default function Navbar() {
  return (
    <header className="site-header">
      <div className="site-header__inner">
        <NavLink className="brand" to="/" aria-label="SignBridge home">
          <span className="brand__mark">
            <Hand size={21} strokeWidth={2.2} />
          </span>
          <span className="brand__name">SignBridge</span>
        </NavLink>

        <nav className="main-nav" aria-label="Main navigation">
          {links.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `main-nav__link${isActive ? " main-nav__link--active" : ""}`
              }
            >
              <Icon size={16} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <BackendStatus />
      </div>
    </header>
  );
}   