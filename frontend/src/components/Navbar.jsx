import { LogOut, UserRound } from "lucide-react";
import { Link, useLocation } from "react-router-dom";

import { useAuth } from "../context/AuthContext.jsx";

const titles = {
  "/": "Dashboard",
  "/documents": "Documents",
  "/alerts": "Alerts",
  "/reports": "Reports",
  "/chat": "Chat",
  "/auth": "Account"
};

export default function Navbar() {
  const location = useLocation();
  const { user, logout, isAuthenticated } = useAuth();
  const baseTitle = titles[location.pathname] || "Workspace";

  return (
    <header className="topbar">
      <div>
        <h1>{baseTitle}</h1>
        <p>{new Date().toLocaleDateString(undefined, { dateStyle: "full" })}</p>
      </div>

      <div className="topbar-actions">
        {isAuthenticated ? (
          <>
            <span className="user-chip">
              <UserRound size={16} />
              {user?.name || "Admin"}
            </span>
            <button className="icon-button" type="button" onClick={logout} title="Sign out">
              <LogOut size={18} />
            </button>
          </>
        ) : (
          <Link className="button secondary" to="/auth">
            <UserRound size={16} />
            Sign in
          </Link>
        )}
      </div>
    </header>
  );
}

