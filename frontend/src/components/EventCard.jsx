import { CalendarDays, MapPin, Ticket, Users } from "lucide-react";

import { formatEventDate, formatPrice, isEventStarted } from "../lib/format";

export default function EventCard({ event, onBook }) {
  const started = isEventStarted(event.starts_at);
  const soldOut = event.seats_available === 0;
  const disabled = started || soldOut;

  return (
    <article className="glass-card ticket-notch group flex h-full flex-col overflow-hidden p-5 transition duration-300 hover:-translate-y-0.5 hover:border-ember-400/30 sm:p-6">
      <div className="flex items-start justify-between gap-3">
        <span className="pill border-ember-400/30 bg-ember-400/10 text-ember-400">
          {event.category}
        </span>
        <span className="font-mono text-[11px] uppercase tracking-wider text-slate-500">
          {event.event_code}
        </span>
      </div>

      <h3 className="mt-4 font-display text-xl font-semibold leading-snug text-white">
        {event.name}
      </h3>

      <dl className="mt-4 space-y-2 text-sm text-slate-400">
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 shrink-0 text-coral-400" aria-hidden="true" />
          <dd>{event.venue}</dd>
        </div>
        <div className="flex items-center gap-2">
          <CalendarDays className="h-4 w-4 shrink-0 text-ember-400" aria-hidden="true" />
          <dd>{formatEventDate(event.starts_at)}</dd>
        </div>
        <div className="flex items-center gap-2">
          <Users className="h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
          <dd>{soldOut ? "No seats remaining" : `${event.seats_available} seats left`}</dd>
        </div>
      </dl>

      <div className="mt-6 flex items-end justify-between gap-3 border-t border-dashed border-white/10 pt-4">
        <div>
          <p className="text-[10px] uppercase tracking-[0.2em] text-slate-500">From</p>
          <p className="font-display text-2xl font-semibold text-white">
            {formatPrice(event.price)}
          </p>
        </div>
        <div className="text-right">
          {started && !soldOut && (
            <p className="mb-1.5 text-xs text-slate-500">Event has started</p>
          )}
          <button
            type="button"
            className={soldOut ? "btn-secondary" : "btn-primary"}
            disabled={disabled}
            onClick={() => onBook?.(event)}
          >
            <Ticket className="h-4 w-4" aria-hidden="true" />
            {soldOut ? "Sold out" : "Book tickets"}
          </button>
        </div>
      </div>
    </article>
  );
}
