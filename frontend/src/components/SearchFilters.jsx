import { RotateCcw, Search, SlidersHorizontal } from "lucide-react";
import { useState } from "react";

const EMPTY = {
  name: "",
  venue: "",
  category: "",
  start_from: "",
  start_to: "",
  min_price: "",
  max_price: "",
};

const CATEGORIES = ["concert", "conference", "workshop", "theatre", "sports", "other"];

export default function SearchFilters({ onSearch, onClear }) {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");

  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }));
  };

  const buildParams = () => {
    const params = {};
    for (const [key, value] of Object.entries(form)) {
      const trimmed = value.trim();
      if (!trimmed) {
        continue;
      }
      if (key === "start_from") {
        params[key] = `${trimmed}T00:00:00Z`;
      } else if (key === "start_to") {
        params[key] = `${trimmed}T23:59:59Z`;
      } else {
        params[key] = trimmed;
      }
    }
    return params;
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    if (form.start_from && form.start_to && form.start_from > form.start_to) {
      setError("Start date must be before end date.");
      return;
    }
    if (
      form.min_price !== "" &&
      form.max_price !== "" &&
      Number(form.min_price) > Number(form.max_price)
    ) {
      setError("Minimum price cannot exceed maximum price.");
      return;
    }
    setError("");
    onSearch(buildParams());
  };

  const handleClear = () => {
    setForm(EMPTY);
    setError("");
    onClear();
  };

  return (
    <section className="glass-card p-4 sm:p-5">
      <div className="mb-4 flex items-center gap-2">
        <SlidersHorizontal className="h-4 w-4 text-ember-400" aria-hidden="true" />
        <h2 className="font-display text-base font-semibold">Search & filter</h2>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="label" htmlFor="filter-name">
              Name
            </label>
            <input
              id="filter-name"
              className="field"
              value={form.name}
              onChange={update("name")}
              placeholder="Jazz night"
            />
          </div>
          <div>
            <label className="label" htmlFor="filter-venue">
              Venue
            </label>
            <input
              id="filter-venue"
              className="field"
              value={form.venue}
              onChange={update("venue")}
              placeholder="Blue Hall"
            />
          </div>
          <div>
            <label className="label" htmlFor="filter-category">
              Category
            </label>
            <select
              id="filter-category"
              className="field"
              value={form.category}
              onChange={update("category")}
            >
              <option value="">All categories</option>
              {CATEGORIES.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="filter-max-price">
              Max price
            </label>
            <input
              id="filter-max-price"
              className="field"
              type="number"
              min="0"
              step="0.01"
              value={form.max_price}
              onChange={update("max_price")}
              placeholder="100"
            />
          </div>
          <div>
            <label className="label" htmlFor="filter-from-date">
              From date
            </label>
            <input
              id="filter-from-date"
              className="field"
              type="date"
              value={form.start_from}
              onChange={update("start_from")}
            />
          </div>
          <div>
            <label className="label" htmlFor="filter-to-date">
              To date
            </label>
            <input
              id="filter-to-date"
              className="field"
              type="date"
              value={form.start_to}
              onChange={update("start_to")}
            />
          </div>
          <div>
            <label className="label" htmlFor="filter-min-price">
              Min price
            </label>
            <input
              id="filter-min-price"
              className="field"
              type="number"
              min="0"
              step="0.01"
              value={form.min_price}
              onChange={update("min_price")}
              placeholder="0"
            />
          </div>
        </div>

        {error && (
          <p role="alert" className="rounded-xl border border-coral-500/40 bg-coral-500/10 px-3 py-2 text-sm text-coral-400">
            {error}
          </p>
        )}

        <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
          <button type="button" className="btn-secondary" onClick={handleClear}>
            <RotateCcw className="h-4 w-4" aria-hidden="true" />
            Clear filters
          </button>
          <button type="submit" className="btn-primary">
            <Search className="h-4 w-4" aria-hidden="true" />
            Apply filters
          </button>
        </div>
      </form>
    </section>
  );
}
