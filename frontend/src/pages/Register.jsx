import { ArrowRight, Ticket } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

export default function Register() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    confirm: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to="/events" replace />;
  }

  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!form.full_name.trim() || !form.email.trim()) {
      setError("Enter your name and email to create an account.");
      return;
    }
    if (form.password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    if (form.password !== form.confirm) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    setError("");
    try {
      await register({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        password: form.password,
      });
      navigate("/events", { replace: true });
    } catch (registerError) {
      setError(registerError?.message || "Unable to create your account right now.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-center px-4 py-10">
      <Link to="/login" className="mb-8 inline-flex items-center gap-2.5 self-start">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-ember-400 to-coral-400 text-midnight-950 shadow-glow">
          <Ticket className="h-5 w-5" aria-hidden="true" />
        </span>
        <span className="font-display text-xl font-semibold tracking-tight">Eventide</span>
      </Link>

      <section className="glass-card p-6 sm:p-8">
        <p className="eyebrow">Join the guest list</p>
        <h1 className="mt-2 font-display text-3xl font-semibold">Create your account</h1>
        <p className="mt-2 text-sm text-slate-400">
          Public registration always creates an attendee account. Admin accounts are seeded
          or provisioned separately.
        </p>

        <form onSubmit={handleSubmit} className="mt-7 space-y-4" noValidate>
          <div>
            <label className="label" htmlFor="register-name">
              Full name
            </label>
            <input
              id="register-name"
              className="field"
              autoComplete="name"
              value={form.full_name}
              onChange={update("full_name")}
              placeholder="Ada Lovelace"
            />
          </div>

          <div>
            <label className="label" htmlFor="register-email">
              Email
            </label>
            <input
              id="register-email"
              className="field"
              type="email"
              autoComplete="email"
              value={form.email}
              onChange={update("email")}
              placeholder="you@example.com"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label" htmlFor="register-password">
                Password
              </label>
              <input
                id="register-password"
                className="field"
                type="password"
                autoComplete="new-password"
                value={form.password}
                onChange={update("password")}
                placeholder="8+ characters"
              />
            </div>
            <div>
              <label className="label" htmlFor="register-confirm">
                Confirm password
              </label>
              <input
                id="register-confirm"
                className="field"
                type="password"
                autoComplete="new-password"
                value={form.confirm}
                onChange={update("confirm")}
                placeholder="Repeat password"
              />
            </div>
          </div>

          {error && (
            <p role="alert" className="rounded-xl border border-coral-500/40 bg-coral-500/10 px-3 py-2 text-sm text-coral-400">
              {error}
            </p>
          )}

          <button type="submit" className="btn-primary w-full" disabled={submitting}>
            {submitting ? "Creating account…" : "Create account"}
            {!submitting && <ArrowRight className="h-4 w-4" aria-hidden="true" />}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-400">
          Already have an account?{" "}
          <Link className="font-semibold text-ember-400 hover:text-ember-500" to="/login">
            Sign in
          </Link>
        </p>
      </section>
    </div>
  );
}
