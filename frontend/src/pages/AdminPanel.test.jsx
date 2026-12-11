import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import AdminPanel from "./AdminPanel";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    del: vi.fn(),
  },
}));

vi.mock("../context/AuthContext", () => ({
  useAuth: vi.fn(),
}));

const future = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString();
const event = {
  id: 10,
  event_code: "JAZZ-2026",
  name: "Winter Jazz Night",
  venue: "Blue Hall",
  category: "concert",
  starts_at: future,
  price: 49.99,
  seats_available: 12,
  created_at: future,
  updated_at: future,
};

function renderPage() {
  return render(
    <MemoryRouter>
      <AdminPanel />
    </MemoryRouter>,
  );
}

async function fillEventForm(user, overrides = {}) {
  const values = {
    "Event code": "NEW-2027",
    Name: "New Year Gala",
    Venue: "Grand Hall",
    Category: "concert",
    "Starts at": "2027-01-15T19:30",
    Price: "75.50",
    "Seats available": "30",
    ...overrides,
  };
  for (const [label, value] of Object.entries(values)) {
    const field = screen.getByLabelText(label);
    if (label === "Category") {
      await user.selectOptions(field, value);
    } else {
      await user.clear(field);
      if (value) {
        await user.type(field, value);
      }
    }
  }
}

describe("AdminPanel", () => {
  beforeEach(() => {
    useAuth.mockReturnValue({ token: "admin-token", user: { id: 1, role: "admin" } });
    api.get.mockReset();
    api.post.mockReset();
    api.put.mockReset();
    api.del.mockReset();
    api.get.mockResolvedValue([event]);
  });

  it("lists events and creates a new one", async () => {
    api.post.mockResolvedValue({ ...event, id: 11, event_code: "NEW-2027" });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Winter Jazz Night");

    await user.click(screen.getByRole("button", { name: /new event/i }));
    await fillEventForm(user);
    await user.click(screen.getByRole("button", { name: /create event/i }));

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(
        "/api/events",
        expect.objectContaining({
          event_code: "NEW-2027",
          name: "New Year Gala",
          venue: "Grand Hall",
          category: "concert",
          price: 75.5,
          seats_available: 30,
        }),
        { token: "admin-token" },
      ),
    );
  });

  it("surfaces duplicate event-code errors inline", async () => {
    api.post.mockRejectedValue(
      new Error("An event with this event code already exists"),
    );
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Winter Jazz Night");

    await user.click(screen.getByRole("button", { name: /new event/i }));
    await fillEventForm(user);
    await user.click(screen.getByRole("button", { name: /create event/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/already exists/i);
  });

  it("adds seats through the row action", async () => {
    api.post.mockResolvedValue({ ...event, seats_available: 17 });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Winter Jazz Night");

    await user.click(screen.getByRole("button", { name: /add seats/i }));
    const input = screen.getByLabelText(/seats to add/i);
    await user.clear(input);
    await user.type(input, "5");
    await user.click(screen.getByRole("button", { name: /confirm add seats/i }));

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(
        "/api/events/10/add-seats",
        { seats: 5 },
        { token: "admin-token" },
      ),
    );
    expect(await screen.findByText(/17 seats/i)).toBeInTheDocument();
  });

  it("deletes after confirmation and shows booking-history conflicts", async () => {
    api.del.mockResolvedValueOnce(undefined).mockRejectedValueOnce(
      new Error("Event has bookings and cannot be deleted"),
    );
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Winter Jazz Night");

    await user.click(screen.getByRole("button", { name: /delete/i }));
    await user.click(screen.getByRole("button", { name: /confirm delete/i }));

    await waitFor(() =>
      expect(api.del).toHaveBeenCalledWith("/api/events/10", {
        token: "admin-token",
      }),
    );

    await user.click(await screen.findByRole("button", { name: /delete/i }));
    await user.click(screen.getByRole("button", { name: /confirm delete/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/cannot be deleted/i);
  });

  it("edits an existing event and sends only the form payload", async () => {
    api.put.mockResolvedValue({ ...event, name: "Renamed Night" });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Winter Jazz Night");

    await user.click(screen.getByRole("button", { name: /edit/i }));
    const name = screen.getByLabelText("Name");
    await user.clear(name);
    await user.type(name, "Renamed Night");
    await user.click(screen.getByRole("button", { name: /save changes/i }));

    await waitFor(() =>
      expect(api.put).toHaveBeenCalledWith(
        "/api/events/10",
        expect.objectContaining({ name: "Renamed Night" }),
        { token: "admin-token" },
      ),
    );
  });
});
