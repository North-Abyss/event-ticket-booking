import {
  CalendarPlus,
  Pencil,
  Plus,
  ShieldCheck,
  Trash2,
  Users,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { api } from "../api/client";
import LoadingScreen from "../components/LoadingScreen";
import Modal from "../components/Modal";
import { useAuth } from "../context/AuthContext";
import { formatEventDate, formatPrice } from "../lib/format";

const CATEGORIES = ["concert", "conference", "workshop", "theatre", "sports", "other"];

function toLocalInput(iso) {
  if (!iso) {
    return "";
  }
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  const pad = (value) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours(),
  )}:${pad(date.getMinutes())}`;
}

function EventFormModal({ mode, event, token, onClose, onSaved }) {
  const [values, setValues] = useState(() => ({
    event_code: event?.event_code ?? "",
    name: event?.name ?? "",
    venue: event?.venue ?? "",
    category: event?.category ?? "concert",
    starts_at: toLocalInput(event?.starts_at),
    price: event ? String(event.price) : "",
    seats_available: event ? String(event.seats_available) : "",
  }));
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const update = (field) => (changeEvent) =>
    setValues((current) => ({ ...current, [field]: changeEvent.target.value }));

  const handleSubmit = async (submitEvent) => {
    submitEvent.preventDefault();
    if (
      !values.event_code.trim() ||
      !values.name.trim() ||
      !values.venue.trim() ||
      !values.starts_at ||
      values.price === "" ||
      values.seats_available === ""
    ) {
      setError("All event fields are required.");
      return;
    }
    const price = Number(values.price);
    const seats = Number(values.seats_available);
    if (!Number.isFinite(price) || price < 0) {
      setError("Price must be zero or a positive number.");
      return;
    }
    if (!Number.isInteger(seats) || seats < 0) {
      setError("Seats available must be a whole number of zero or more.");
      return;
    }

    const payload = {
      event_code: values.event_code.trim(),
      name: values.name.trim(),
      venue: values.venue.trim(),
      category: values.category,
      starts_at: new Date(values.starts_at).toISOString(),
      price,
      seats_available: seats,
    };

    setSubmitting(true);
    setError("");
    try {
      if (mode === "edit") {
        await api.put(`/api/events/${event.id}`, payload, { token });
      } else {
        await api.post("/api/events", payload, { token });
      }
      await onSaved();
      onClose();
    } catch (submitError) {
      setError(submitError?.message || "Unable to save this event.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      title={mode === "edit" ? "Edit event" : "Create event"}
      subtitle={
        mode === "edit" ? event.event_code : "Publish a new event to the storefront."
      }
      onClose={onClose}
      width="max-w-2xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label" htmlFor="event-code">
              Event code
            </label>
            <input
              id="event-code"
              className="field font-mono uppercase"
              value={values.event_code}
              onChange={update("event_code")}
              placeholder="JAZZ-2027"
            />
          </div>
          <div>
            <label className="label" htmlFor="event-category">
              Category
            </label>
            <select
              id="event-category"
              className="field"
              value={values.category}
              onChange={update("category")}
            >
              {CATEGORIES.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label" htmlFor="event-name">
              Name
            </label>
            <input
              id="event-name"
              className="field"
              value={values.name}
              onChange={update("name")}
              placeholder="Winter Jazz Night"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="label" htmlFor="event-venue">
              Venue
            </label>
            <input
              id="event-venue"
              className="field"
              value={values.venue}
              onChange={update("venue")}
              placeholder="Blue Hall"
            />
          </div>
          <div>
            <label className="label" htmlFor="event-starts-at">
              Starts at
            </label>
            <input
              id="event-starts-at"
              className="field"
              type="datetime-local"
              value={values.starts_at}
              onChange={update("starts_at")}
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label" htmlFor="event-price">
                Price
              </label>
              <input
                id="event-price"
                className="field"
                type="number"
                min="0"
                step="0.01"
                value={values.price}
                onChange={update("price")}
                placeholder="49.99"
              />
            </div>
            <div>
              <label className="label" htmlFor="event-seats">
                Seats available
              </label>
              <input
                id="event-seats"
                className="field"
                type="number"
                min="0"
                step="1"
                value={values.seats_available}
                onChange={update("seats_available")}
                placeholder="100"
              />
            </div>
          </div>
        </div>

        {error && (
          <p role="alert" className="rounded-xl border border-coral-500/40 bg-coral-500/10 px-3 py-2 text-sm text-coral-400">
            {error}
          </p>
        )}

        <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <button type="button" className="btn-secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </button>
          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting
              ? "Saving…"
              : mode === "edit"
                ? "Save changes"
                : "Create event"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function AddSeatsModal({ event, token, onClose, onUpdated }) {
  const [seats, setSeats] = useState("1");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (submitEvent) => {
    submitEvent.preventDefault();
    const parsed = Number(seats);
    if (!Number.isInteger(parsed) || parsed < 1) {
      setError("Add at least one whole seat.");
      return;
    }

    setSubmitting(true);
    setError("");
    try {
      const updated = await api.post(
        `/api/events/${event.id}/add-seats`,
        { seats: parsed },
        { token },
      );
      onUpdated(updated);
      onClose();
    } catch (submitError) {
      setError(submitError?.message || "Unable to add seats.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      title="Add seats"
      subtitle={`${event.name} currently has ${event.seats_available} seats.`}
      onClose={onClose}
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div>
          <label className="label" htmlFor="seats-to-add">
            Seats to add
          </label>
          <input
            id="seats-to-add"
            className="field"
            type="number"
            min="1"
            step="1"
            value={seats}
            onChange={(changeEvent) => setSeats(changeEvent.target.value)}
          />
        </div>

        {error && (
          <p role="alert" className="rounded-xl border border-coral-500/40 bg-coral-500/10 px-3 py-2 text-sm text-coral-400">
            {error}
          </p>
        )}

        <div className="flex justify-end gap-2">
          <button type="button" className="btn-secondary" onClick={onClose} disabled={submitting}>
            Close
          </button>
          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? "Adding…" : "Confirm add seats"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

export default function AdminPanel() {
  const { token } = useAuth();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formState, setFormState] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [seatsTarget, setSeatsTarget] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.get("/api/events?include_past=true", { token });
      setEvents(Array.isArray(data) ? data : []);
    } catch (loadError) {
      setError(loadError?.message || "Unable to load the event catalogue.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    load();
  }, [load]);

  const replaceEvent = (updated) => {
    setEvents((current) =>
      current.map((item) => (item.id === updated.id ? updated : item)),
    );
  };

  const confirmDelete = async () => {
    setDeleting(true);
    setError("");
    try {
      await api.del(`/api/events/${deleteTarget.id}`, { token });
      setDeleteTarget(null);
      await load();
    } catch (deleteError) {
      setError(deleteError?.message || "Unable to delete this event.");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <section className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="eyebrow flex items-center gap-2">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            Admin workspace
          </p>
          <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
            Manage events
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-400">
            Create and edit events, top up inventory, or remove events that have no booking
            history.
          </p>
        </div>
        <button
          type="button"
          className="btn-primary self-start sm:self-auto"
          onClick={() => setFormState({ mode: "create", event: null })}
        >
          <CalendarPlus className="h-4 w-4" aria-hidden="true" />
          New event
        </button>
      </section>

      {error && (
        <p role="alert" className="rounded-2xl border border-coral-500/40 bg-coral-500/10 px-4 py-3 text-sm text-coral-400">
          {error}
        </p>
      )}

      {loading && <LoadingScreen label="Loading the admin catalogue…" />}

      {!loading && events.length === 0 && (
        <div className="glass-card px-6 py-16 text-center">
          <CalendarPlus className="mx-auto h-10 w-10 text-slate-600" aria-hidden="true" />
          <h2 className="mt-4 font-display text-xl font-semibold">No events yet</h2>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-400">
            Publish the first event to open the box office.
          </p>
        </div>
      )}

      {!loading && events.length > 0 && (
        <div className="glass-card overflow-x-auto">
          <table className="w-full min-w-[860px] text-left text-sm">
            <thead className="border-b border-white/10 text-[11px] uppercase tracking-[0.16em] text-slate-500">
              <tr>
                <th className="px-5 py-4 font-semibold">Event</th>
                <th className="px-5 py-4 font-semibold">Category</th>
                <th className="px-5 py-4 font-semibold">Starts</th>
                <th className="px-5 py-4 font-semibold">Price</th>
                <th className="px-5 py-4 font-semibold">Seats</th>
                <th className="px-5 py-4 text-right font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {events.map((event) => (
                <tr key={event.id} className="align-middle transition hover:bg-white/[0.03]">
                  <td className="px-5 py-4">
                    <p className="font-semibold text-white">{event.name}</p>
                    <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                      {event.event_code} · {event.venue}
                    </p>
                  </td>
                  <td className="px-5 py-4">
                    <span className="pill border-white/10 bg-white/5 text-slate-300">
                      {event.category}
                    </span>
                  </td>
                  <td className="px-5 py-4 text-slate-400">{formatEventDate(event.starts_at)}</td>
                  <td className="px-5 py-4 font-medium text-slate-200">
                    {formatPrice(event.price)}
                  </td>
                  <td className="px-5 py-4">
                    <span className="inline-flex items-center gap-1.5 text-slate-300">
                      <Users className="h-4 w-4 text-ember-400" aria-hidden="true" />
                      {event.seats_available} seats
                    </span>
                  </td>
                  <td className="px-5 py-4">
                    <div className="flex justify-end gap-1.5">
                      <button
                        type="button"
                        className="btn-ghost !px-2.5 !py-1.5 text-xs"
                        onClick={() => setSeatsTarget(event)}
                      >
                        <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                        Add seats
                      </button>
                      <button
                        type="button"
                        className="btn-ghost !px-2.5 !py-1.5 text-xs"
                        onClick={() => setFormState({ mode: "edit", event })}
                      >
                        <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                        Edit
                      </button>
                      <button
                        type="button"
                        className="btn-ghost !px-2.5 !py-1.5 text-xs text-coral-400 hover:bg-coral-500/10"
                        onClick={() => setDeleteTarget(event)}
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {formState && (
        <EventFormModal
          mode={formState.mode}
          event={formState.event}
          token={token}
          onClose={() => setFormState(null)}
          onSaved={load}
        />
      )}

      {seatsTarget && (
        <AddSeatsModal
          event={seatsTarget}
          token={token}
          onClose={() => setSeatsTarget(null)}
          onUpdated={replaceEvent}
        />
      )}

      {deleteTarget && (
        <Modal
          title="Delete event"
          subtitle={`${deleteTarget.name} (${deleteTarget.event_code})`}
          onClose={() => setDeleteTarget(null)}
        >
          <p className="text-sm text-slate-400">
            Deleting is permanent. Events with any booking history cannot be removed — cancel
            or keep those records instead.
          </p>
          <div className="mt-5 flex justify-end gap-2">
            <button
              type="button"
              className="btn-secondary"
              onClick={() => setDeleteTarget(null)}
              disabled={deleting}
            >
              Keep event
            </button>
            <button
              type="button"
              className="btn-danger"
              onClick={confirmDelete}
              disabled={deleting}
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" />
              {deleting ? "Deleting…" : "Confirm delete"}
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}
