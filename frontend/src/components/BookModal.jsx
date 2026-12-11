import { Minus, Plus, Ticket } from "lucide-react";
import { useState } from "react";

import { formatEventDate, formatPrice } from "../lib/format";
import Modal from "./Modal";

export default function BookModal({ event, onClose, onBook }) {
  const [tickets, setTickets] = useState("1");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const maxTickets = event.seats_available;

  const parsed = Number(tickets);
  const numericTickets = Number.isInteger(parsed) && parsed > 0 ? parsed : 0;
  const total = numericTickets * Number(event.price);

  const step = (delta) => {
    const next = Math.min(maxTickets, Math.max(1, numericTickets + delta));
    setTickets(String(next));
  };

  const handleSubmit = async (submitEvent) => {
    submitEvent.preventDefault();
    if (submitting) {
      return;
    }
    if (!Number.isInteger(parsed) || parsed < 1) {
      setError("Choose at least 1 ticket.");
      return;
    }
    if (parsed > maxTickets) {
      setError(`Only ${maxTickets} seats are available.`);
      return;
    }

    setSubmitting(true);
    setError("");
    try {
      await onBook(parsed);
    } catch (bookingError) {
      setError(bookingError?.message || "Unable to complete this booking.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      title="Reserve your seats"
      subtitle={`${event.name} · ${formatEventDate(event.starts_at)}`}
      onClose={onClose}
    >
      <form onSubmit={handleSubmit} className="space-y-5" noValidate>
        <div className="rounded-2xl border border-white/10 bg-midnight-900/70 p-4 text-sm">
          <div className="flex items-center justify-between text-slate-400">
            <span>Price per ticket</span>
            <span className="font-medium text-slate-200">{formatPrice(event.price)}</span>
          </div>
          <div className="mt-2 flex items-center justify-between text-slate-400">
            <span>Remaining</span>
            <span className="font-medium text-slate-200">{event.seats_available} seats</span>
          </div>
        </div>

        <div>
          <label className="label" htmlFor="ticket-count">
            Tickets
          </label>
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="btn-secondary h-10 w-10 !p-0"
              onClick={() => step(-1)}
              disabled={numericTickets <= 1 || submitting}
              aria-label="Decrease tickets"
            >
              <Minus className="h-4 w-4" aria-hidden="true" />
            </button>
            <input
              id="ticket-count"
              className="field text-center text-lg font-semibold"
              type="number"
              inputMode="numeric"
              min="1"
              max={maxTickets}
              step="1"
              value={tickets}
              onChange={(changeEvent) => setTickets(changeEvent.target.value)}
              disabled={submitting}
            />
            <button
              type="button"
              className="btn-secondary h-10 w-10 !p-0"
              onClick={() => step(1)}
              disabled={numericTickets >= maxTickets || submitting}
              aria-label="Increase tickets"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>

        {error && (
          <p role="alert" className="rounded-xl border border-coral-500/40 bg-coral-500/10 px-3 py-2 text-sm text-coral-400">
            {error}
          </p>
        )}

        <div className="flex items-center justify-between rounded-2xl border border-ember-400/25 bg-ember-400/10 px-4 py-3">
          <span className="text-sm font-medium text-slate-300">Total</span>
          <span className="font-display text-2xl font-semibold text-ember-400">
            {formatPrice(total)}
          </span>
        </div>

        <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <button type="button" className="btn-secondary" onClick={onClose} disabled={submitting}>
            Keep browsing
          </button>
          <button type="submit" className="btn-primary" disabled={submitting}>
            <Ticket className="h-4 w-4" aria-hidden="true" />
            {submitting ? "Booking…" : "Confirm booking"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
