import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import MyBookings from "./MyBookings";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

vi.mock("../context/AuthContext", () => ({
  useAuth: vi.fn(),
}));

const future = new Date(Date.now() + 5 * 24 * 60 * 60 * 1000).toISOString();
const past = new Date(Date.now() - 5 * 24 * 60 * 60 * 1000).toISOString();

function booking(overrides = {}) {
  return {
    id: 1,
    user_id: 1,
    event_id: 10,
    tickets: 2,
    unit_price: 49.99,
    total_price: 99.98,
    status: "confirmed",
    booked_at: "2026-12-01T10:00:00Z",
    cancelled_at: null,
    event: {
      id: 10,
      event_code: "JAZZ-1",
      name: "Winter Jazz Night",
      venue: "Blue Hall",
      category: "concert",
      starts_at: future,
      price: 49.99,
      seats_available: 8,
      created_at: future,
      updated_at: future,
    },
    ...overrides,
  };
}

function renderPage() {
  return render(
    <MemoryRouter>
      <MyBookings />
    </MemoryRouter>,
  );
}

describe("MyBookings", () => {
  beforeEach(() => {
    useAuth.mockReturnValue({ token: "token", user: { id: 1, role: "user" } });
    api.get.mockReset();
    api.post.mockReset();
  });

  it("renders confirmed and cancelled bookings with status badges", async () => {
    api.get.mockResolvedValue([
      booking({ id: 1 }),
      booking({
        id: 2,
        status: "cancelled",
        cancelled_at: "2026-12-02T10:00:00Z",
        event: { ...booking().event, id: 11, name: "Cancelled Show" },
      }),
    ]);

    renderPage();

    expect(await screen.findByText("Winter Jazz Night")).toBeInTheDocument();
    expect(screen.getByText("Cancelled Show")).toBeInTheDocument();
    expect(screen.getAllByText("Confirmed").length).toBeGreaterThan(0);
    expect(screen.getByText("Cancelled")).toBeInTheDocument();
    expect(screen.getAllByText("$99.98").length).toBeGreaterThan(0);
  });

  it("offers cancel only for a confirmed future booking and refreshes after confirmation", async () => {
    const confirmed = booking({ id: 1 });
    const cancelled = booking({
      id: 2,
      status: "cancelled",
      event: { ...booking().event, id: 12, name: "Past Show", starts_at: past },
    });
    api.get
      .mockResolvedValueOnce([confirmed, cancelled])
      .mockResolvedValueOnce([
        { ...confirmed, status: "cancelled", cancelled_at: "2026-12-11T10:00:00Z" },
        cancelled,
      ]);
    api.post.mockResolvedValue({ id: 1, status: "cancelled" });

    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Winter Jazz Night");

    const cancelButtons = screen.getAllByRole("button", { name: /^cancel$/i });
    expect(cancelButtons).toHaveLength(1);

    await user.click(cancelButtons[0]);
    expect(screen.getByText(/cancel this booking/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /confirm cancel/i }));

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/api/bookings/1/cancel", null, {
        token: "token",
      }),
    );
    await waitFor(() => expect(api.get).toHaveBeenCalledTimes(2));
  });

  it("hides cancel once the event has started", async () => {
    api.get.mockResolvedValue([
      booking({
        id: 3,
        event: { ...booking().event, id: 13, name: "Started Show", starts_at: past },
      }),
    ]);

    renderPage();

    expect(await screen.findByText("Started Show")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^cancel$/i })).not.toBeInTheDocument();
  });

  it("shows an empty state", async () => {
    api.get.mockResolvedValue([]);

    renderPage();

    expect(await screen.findByText(/no bookings yet/i)).toBeInTheDocument();
  });
});
