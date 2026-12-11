import { CalendarDays, MapPin, ReceiptText, TicketCheck } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { api } from "../api/client";
import LoadingScreen from "../components/LoadingScreen";
import { useAuth } from "../context/AuthContext";
import { formatEventDate, formatPrice, isBookingCancellable } from "../lib/format";

function statusClasses(status) {
  return status === "confirmed"
    ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-300"
    : "border-slate-500/30 bg-slate-500/10 text-slate-400";
}

export default function MyBookings() {
  const { token } = useAuth();
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [confirmingId, setConfirmingId] = useState(null);
  const [cancellingId, setCancellingId] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.get("/api/bookings/me", { token });
      setBookings(Array.isArray(data) ? data : []);
    } catch (loadError) {
      setError(loadError?.message || "Unable to load your bookings right now.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    load();
  }, [load]);

  const cancel = async (bookingId) => {
    setCancellingId(bookingId);
    setError("");
    try {
      await api.post(`/api/bookings/${bookingId}/cancel`, null, { token });
      setConfirmingId(null);
      await load();
    } catch (cancelError) {
      setError(cancelError?.message || "Unable to cancel this booking.");
    } finally {
      setCancellingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <section>
        <p className="eyebrow">Your ticket wallet</p>
        <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
          My bookings
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-slate-400">
          Confirmed and cancelled bookings are kept here. Cancelling before the event starts
          returns your seats to the pool.
        </p>
      </section>

      {error && (
        <p role="alert" className="rounded-2xl border border-coral-500/40 bg-coral-500/10 px-4 py-3 text-sm text-coral-400">
          {error}
        </p>
      )}

      {loading && <LoadingScreen label="Fetching your ticket stubs…" />}

      {!loading && bookings.length === 0 && (
        <div className="glass-card px-6 py-16 text-center">
          <TicketCheck className="mx-auto h-10 w-10 text-slate-600" aria-hidden="true" />
          <h2 className="mt-4 font-display text-xl font-semibold">No bookings yet</h2>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-400">
            When you reserve seats, your ticket stubs and totals will appear here.
          </p>
        </div>
      )}

      {!loading && bookings.length > 0 && (
        <div className="space-y-4">
          {bookings.map((booking) => {
            const cancellable = isBookingCancellable(booking);
            const confirming = confirmingId === booking.id;
            const cancelling = cancellingId === booking.id;

            return (
              <article key={booking.id} className="glass-card ticket-notch p-5 sm:p-6">
                <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="font-display text-xl font-semibold">
                        {booking.event.name}
                      </h2>
                      <span className={`pill ${statusClasses(booking.status)}`}>
                        {booking.status === "confirmed" ? "Confirmed" : "Cancelled"}
                      </span>
                    </div>

                    <dl className="mt-3 grid gap-x-6 gap-y-2 text-sm text-slate-400 sm:grid-cols-2">
                      <div className="flex items-center gap-2">
                        <CalendarDays className="h-4 w-4 text-ember-400" aria-hidden="true" />
                        <dd>{formatEventDate(booking.event.starts_at)}</dd>
                      </div>
                      <div className="flex items-center gap-2">
                        <MapPin className="h-4 w-4 text-coral-400" aria-hidden="true" />
                        <dd>{booking.event.venue}</dd>
                      </div>
                      <div className="flex items-center gap-2">
                        <ReceiptText className="h-4 w-4 text-slate-500" aria-hidden="true" />
                        <dd>
                          {booking.tickets} {booking.tickets === 1 ? "ticket" : "tickets"} ·{" "}
                          {formatPrice(booking.unit_price)} each
                        </dd>
                      </div>
                      <div className="text-xs text-slate-500">
                        Booked {formatEventDate(booking.booked_at)}
                      </div>
                    </dl>
                  </div>

                  <div className="flex shrink-0 flex-col items-start gap-3 sm:items-end">
                    <div className="text-left sm:text-right">
                      <p className="text-[10px] uppercase tracking-[0.2em] text-slate-500">
                        Total paid
                      </p>
                      <p className="font-display text-2xl font-semibold text-white">
                        {formatPrice(booking.total_price)}
                      </p>
                    </div>

                    {cancellable && !confirming && (
                      <button
                        type="button"
                        className="btn-danger"
                        onClick={() => setConfirmingId(booking.id)}
                      >
                        Cancel
                      </button>
                    )}

                    {confirming && (
                      <div className="w-full rounded-2xl border border-coral-500/30 bg-coral-500/10 p-3 sm:w-64">
                        <p className="text-sm text-coral-400">
                          Cancel this booking? Seats return to the event immediately.
                        </p>
                        <div className="mt-3 flex gap-2">
                          <button
                            type="button"
                            className="btn-danger flex-1"
                            onClick={() => cancel(booking.id)}
                            disabled={cancelling}
                          >
                            {cancelling ? "Cancelling…" : "Confirm cancel"}
                          </button>
                          <button
                            type="button"
                            className="btn-ghost flex-1"
                            onClick={() => setConfirmingId(null)}
                            disabled={cancelling}
                          >
                            Keep booking
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
