import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import EventCard from "./EventCard";

const future = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString();
const past = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();

function makeEvent(overrides = {}) {
  return {
    id: 1,
    event_code: "JAZZ-2026",
    name: "Winter Jazz Night",
    venue: "Blue Hall",
    category: "concert",
    starts_at: future,
    price: 49.99,
    seats_available: 12,
    created_at: future,
    updated_at: future,
    ...overrides,
  };
}

describe("EventCard", () => {
  it("renders event details and allows booking when seats are available", async () => {
    const onBook = vi.fn();
    const user = userEvent.setup();
    render(<EventCard event={makeEvent()} onBook={onBook} />);

    expect(screen.getByText("Winter Jazz Night")).toBeInTheDocument();
    expect(screen.getByText("JAZZ-2026")).toBeInTheDocument();
    expect(screen.getByText(/blue hall/i)).toBeInTheDocument();
    expect(screen.getByText("$49.99")).toBeInTheDocument();
    expect(screen.getByText(/12 seats left/i)).toBeInTheDocument();

    const button = screen.getByRole("button", { name: /book tickets/i });
    expect(button).toBeEnabled();
    await user.click(button);
    expect(onBook).toHaveBeenCalledWith(makeEvent());
  });

  it("disables booking and explains when the event is sold out", () => {
    render(<EventCard event={makeEvent({ seats_available: 0 })} onBook={vi.fn()} />);

    expect(screen.getByRole("button", { name: /sold out/i })).toBeDisabled();
    expect(screen.getByText(/sold out/i)).toBeInTheDocument();
  });

  it("disables booking and explains when the event has started", () => {
    render(<EventCard event={makeEvent({ starts_at: past })} onBook={vi.fn()} />);

    expect(screen.getByRole("button", { name: /book tickets/i })).toBeDisabled();
    expect(screen.getByText(/event has started/i)).toBeInTheDocument();
  });
});
