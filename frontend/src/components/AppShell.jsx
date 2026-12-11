import { CalendarDays, LayoutDashboard, LogOut, ShieldCheck, Ticket } from "lucide-react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

const navLinkClass = ({ isActive }) =>
  `inline-flex items-center gap-2 rounded-full px-3.5 py-2 text-sm font-medium transition ${
    isActive
      ? "bg-ember-400/15 text-ember-400"
      : "text-slate-300 hover:bg-white/5 hover:text-white"
  }`;

export default function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-white/10 bg-midnight-950/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3 sm:px-6">
          <Link to="/events" className="group inline-flex items-center gap-2.5">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-ember-400 to-coral-400 text-midnight-950 shadow-glow">
              <Ticket className="h-5 w-5" aria-hidden="true" />
            </span>
            <span>
              <span className="block font-display text-lg font-semibold leading-none tracking-tight">
                Eventide
              </span>
              <span className="hidden text-[10px] uppercase tracking-[0.24em] text-slate-500 sm:block">
                Book the night
              </span>
            </span>
          </Link>

          <nav className="order-3 flex w-full items-center gap-1 overflow-x-auto sm:order-2 sm:w-auto">
            <NavLink to="/events" className={navLinkClass}>
              <CalendarDays className="h-4 w-4" aria-hidden="true" />
              Events
            </NavLink>
            <NavLink to="/bookings" className={navLinkClass}>
              <LayoutDashboard className="h-4 w-4" aria-hidden="true" />
              My bookings
            </NavLink>
            {user?.role === "admin" && (
              <NavLink to="/admin" className={navLinkClass}>
                <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                Admin
              </NavLink>
            )}
          </nav>

          <div className="order-2 ml-auto flex items-center gap-2 sm:order-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-medium leading-tight">{user?.full_name}</p>
              <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">
                {user?.role}
              </p>
            </div>
            <button type="button" onClick={handleLogout} className="btn-ghost" aria-label="Log out">
              <LogOut className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">Log out</span>
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
        <Outlet />
      </main>

      <footer className="mx-auto max-w-6xl px-4 pb-8 pt-4 text-xs text-slate-600 sm:px-6">
        Eventide — general-admission ticketing demo. Prices in USD.
      </footer>
    </div>
  );
}
