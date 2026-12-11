import { ShieldAlert } from "lucide-react";
import { Navigate, Outlet } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import LoadingScreen from "./LoadingScreen";

export default function AdminRoute() {
  const { user, loading } = useAuth();

  if (loading) {
    return <LoadingScreen label="Checking permissions…" />;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (user.role !== "admin") {
    return (
      <section className="glass-card mx-auto mt-10 max-w-xl p-8 text-center">
        <ShieldAlert className="mx-auto mb-4 h-10 w-10 text-coral-400" aria-hidden="true" />
        <h1 className="font-display text-2xl font-semibold">Admin access only</h1>
        <p className="mt-2 text-sm text-slate-400">
          This workspace is reserved for Eventide administrators. Ask an organiser if you
          need access.
        </p>
      </section>
    );
  }
  return <Outlet />;
}
