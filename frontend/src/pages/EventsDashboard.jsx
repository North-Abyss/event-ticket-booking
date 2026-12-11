import { CalendarSearch, PartyPopper } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { api } from "../api/client";
import BookModal from "../components/BookModal";
import EventCard from "../components/EventCard";
import LoadingScreen from "../components/LoadingScreen";
import SearchFilters from "../components/SearchFilters";
import { useAuth } from "../context/AuthContext";

function searchPath(params) {
  if (!params || Object.keys(params).length === 0) {
    return "/api/events";
  }
  const query = new URLSearchParams(params).toString();
  return `/api/events/search?${query}`;
}

export default function EventsDashboard() {
  const { token } = useAuth();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeParams, setActiveParams] = useState(null);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [notice, setNotice] = useState("");

  const load = useCallback(
    async (params) => {
      setLoading(true);
      setError("");
      try {
        const data = await api.get(searchPath(params), { token });
        setEvents(Array.isArray(data) ? data : []);
      } catch (loadError) {
        setError(loadError?.message || "Unable to load events right now.");
      } finally {
        setLoading(false);
      }
    },
    [token],
  );

  useEffect(() => {
    load(null);
  }, [load]);

  const handleSearch = (params) => {
    setActiveParams(params);
    load(params);
  };

  const handleClear = () => {
    setActiveParams(null);
    load(null);
  };

  const handleBook = async (tickets) => {
    const event = selectedEvent;
    try {
      const booking = await api.post(
        `/api/events/${event.id}/book`,
        { tickets },
        { token },
      );
      setSelectedEvent(null);
      setNotice(
        `Booked ${booking.tickets} ${booking.tickets === 1 ? "seat" : "seats"} for ${event.name}.`,
      );
      await load(activeParams);
    } catch (bookError) {
      if (bookError?.status === 409) {
        load(activeParams);
      }
      throw bookError;
    }
  };

  const filtered = activeParams && Object.keys(activeParams).length > 0;

  return (
    <div className="space-y-7">
      <section className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="eyebrow">Now showing</p>
          <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
            Upcoming events
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-400">
            Search the calendar, compare venues, and reserve general-admission seats before
            they sell out.
          </p>
        </div>
        <div className="glass-card flex items-center gap-3 px-4 py-3 text-sm text-slate-300">
          <CalendarSearch className="h-5 w-5 text-ember-400" aria-hidden="true" />
          <span>
            <strong className="text-white">{events.length}</strong>{" "}
            {filtered ? "matching events" : "events on sale"}
          </span>
        </div>
      </section>

      <SearchFilters onSearch={handleSearch} onClear={handleClear} />

      {notice && (
        <div
          role="status"
          className="flex items-center gap-3 rounded-2xl border border-emerald-400/30 bg-emerald-400/10 px-4 py-3 text-sm text-emerald-300"
        >
          <PartyPopper className="h-4 w-4" aria-hidden="true" />
          {notice}
        </div>
      )}

      {loading && <LoadingScreen label="Loading the line-up…" />}

      {!loading && error && (
        <div role="alert" className="glass-card p-6 text-sm text-coral-400">
          {error}
          <button type="button" className="btn-secondary ml-4" onClick={() => load(activeParams)}>
            Try again
          </button>
        </div>
      )}

      {!loading && !error && events.length === 0 && (
        <div className="glass-card px-6 py-16 text-center">
          <CalendarSearch className="mx-auto h-10 w-10 text-slate-600" aria-hidden="true" />
          <h2 className="mt-4 font-display text-xl font-semibold">No events found</h2>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-400">
            {filtered
              ? "Try widening your filters or clearing the search to see the full calendar."
              : "There are no upcoming events yet. Check back soon."}
          </p>
        </div>
      )}

      {!loading && !error && events.length > 0 && (
        <div className="stagger-in grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {events.map((event) => (
            <EventCard key={event.id} event={event} onBook={setSelectedEvent} />
          ))}
        </div>
      )}

      {selectedEvent && (
        <BookModal
          event={selectedEvent}
          onClose={() => setSelectedEvent(null)}
          onBook={handleBook}
        />
      )}
    </div>
  );
}
