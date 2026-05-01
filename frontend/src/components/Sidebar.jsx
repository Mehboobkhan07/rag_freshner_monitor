import {
  Bell,
  Bot,
  FileSearch,
  Gauge,
  LayoutDashboard,
  ShieldCheck
} from "lucide-react";
import { NavLink } from "react-router-dom";

const navItems = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/documents", label: "Documents", icon: FileSearch },
  { to: "/alerts", label: "Alerts", icon: Bell },
  { to: "/reports", label: "Reports", icon: Gauge },
  { to: "/chat", label: "Chat", icon: Bot }
];

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <NavLink className="brand" to="/" aria-label="RAG Freshness Monitor">
        <span className="brand-mark">
          <ShieldCheck size={22} />
        </span>
        <span>
          <strong>RAG Freshness</strong>
          <small>Monitor</small>
        </span>
      </NavLink>

      <nav className="side-nav" aria-label="Primary navigation">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            >
              <Icon size={18} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </aside>
  );
}

