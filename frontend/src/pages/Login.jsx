import { ArrowRight, CalendarHeart, KeyRound, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to="/events" replace />;
  }

  const fillDemoAdmin = () => {
    setEmail("admin@eventide.dev");
    setPassword("AdminPass123!");
    setError("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!email.trim() || !password) {
      setError("Enter your email and password to continue.");
      return;
    }

    setSubmitting(true);
    setError("");
    try {
      await login(email.trim(), password);
      navigate("/events", { replace: true });
    } catch (loginError) {
      setError(loginError?.message || "Unable to sign in right now.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto grid min-h-screen w-full max-w-6xl items-center gap-10 px-4 py-10 lg:grid-cols-[1.1fr_0.9fr] lg:px-8">
      <section className="hidden lg:block">
        <p className="eyebrow">Incubyte TDD Kata</p>
        <h1 className="mt-4 font-display text-5xl font-semibold leading-[1.05] tracking-tight">
          Find your next
          <span className="block bg-gradient-to-r from-ember-400 to-coral-400 bg-clip-text text-transparent">
            unforgettable night.
          </span>
        </h1>
        <p className="mt-5 max-w-lg text-base leading-relaxed text-slate-400">
          Browse upcoming events, reserve general-admission seats in seconds, and keep
          every ticket stub in one place. Admins get a dedicated workspace for events and
          inventory.
        </p>

        <div className="mt-10 grid max-w-lg gap-3">
          {[
            "Live search across name, venue, category, date, and price",
            "Atomic booking — the last seat goes to exactly one attendee",
            "Owner-only cancellations restore inventory instantly",
          ].map((item) => (
            <div key={item} className="flex items-start gap-3 text-sm text-slate-300">
              <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-ember-400" aria-hidden="true" />
              <span>{item}</span>
            </div>
          ))}
        </div>

        <div className="mt-12 flex items-center gap-3 text-xs text-slate-500">
          <CalendarHeart className="h-4 w-4 text-coral-400" aria-hidden="true" />
          Demo admin is seeded on first backend start.
        </div>
      </section>

      <section className="glass-card w-full p-6 sm:p-8">
        <div className="mb-8">
          <p className="eyebrow">Welcome back</p>
          <h2 className="mt-2 font-display text-3xl font-semibold">Sign in to Eventide</h2>
          <p className="mt-2 text-sm text-slate-400">
            Use your attendee account, or try the seeded admin demo.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div>
            <label className="label" htmlFor="login-email">
              Email
            </label>
            <input
              id="login-email"
              className="field"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
            />
          </div>

          <div>
            <label className="label" htmlFor="login-password">
              Password
            </label>
            <input
              id="login-password"
              className="field"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Your password"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-xl border border-coral-500/40 bg-coral-500/10 px-3 py-2 text-sm text-coral-400">
              {error}
            </p>
          )}

          <button type="submit" className="btn-primary w-full" disabled={submitting}>
            {submitting ? "Signing in…" : "Sign in"}
            {!submitting && <ArrowRight className="h-4 w-4" aria-hidden="true" />}
          </button>
        </form>

        <div className="mt-5 rounded-2xl border border-white/10 bg-midnight-900/70 p-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-sm font-semibold text-slate-200">Reviewing the demo?</p>
              <p className="mt-1 font-mono text-[11px] leading-relaxed text-slate-500">
                admin@eventide.dev
                <br />
                AdminPass123!
              </p>
            </div>
            <button type="button" onClick={fillDemoAdmin} className="btn-secondary shrink-0">
              <KeyRound className="h-4 w-4" aria-hidden="true" />
              Use demo admin
            </button>
          </div>
        </div>

        <p className="mt-6 text-center text-sm text-slate-400">
          New to Eventide?{" "}
          <Link className="font-semibold text-ember-400 hover:text-ember-500" to="/register">
            Create an account
          </Link>
        </p>
      </section>
    </div>
  );
}
