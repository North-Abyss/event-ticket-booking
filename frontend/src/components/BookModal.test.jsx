import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import BookModal from "./BookModal";

const event = {
  id: 5,
  event_code: "JAZZ-2026",
  name: "Winter Jazz Night",
  venue: "Blue Hall",
  category: "concert",
  starts_at: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString(),
  price: 49.99,
  seats_available: 5,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

async function setTickets(user, value) {
  const input = screen.getByLabelText(/tickets/i);
  await user.clear(input);
  if (value !== "") {
    await user.type(input, String(value));
  }
}

describe("BookModal", () => {
  it("rejects zero tickets before calling the API", async () => {
    const onBook = vi.fn();
    const user = userEvent.setup();
    render(<BookModal event={event} onClose={vi.fn()} onBook={onBook} />);

    await setTickets(user, 0);
    await user.click(screen.getByRole("button", { name: /confirm booking/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/at least 1 ticket/i);
    expect(onBook).not.toHaveBeenCalled();
  });

  it("rejects more tickets than remaining seats", async () => {
    const onBook = vi.fn();
    const user = userEvent.setup();
    render(<BookModal event={event} onClose={vi.fn()} onBook={onBook} />);

    await setTickets(user, 9);
    await user.click(screen.getByRole("button", { name: /confirm booking/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/only 5 seats/i);
    expect(onBook).not.toHaveBeenCalled();
  });

  it("computes the total and submits a whole ticket count", async () => {
    const onBook = vi.fn().mockResolvedValue(undefined);
    const user = userEvent.setup();
    render(<BookModal event={event} onClose={vi.fn()} onBook={onBook} />);

    await setTickets(user, 2);
    expect(screen.getByText("$99.98")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /confirm booking/i }));

    await waitFor(() => expect(onBook).toHaveBeenCalledWith(2));
  });

  it("shows a server conflict message and does not close", async () => {
    const onBook = vi.fn().mockRejectedValue(new Error("This event is sold out"));
    const onClose = vi.fn();
    const user = userEvent.setup();
    render(<BookModal event={event} onClose={onClose} onBook={onBook} />);

    await user.click(screen.getByRole("button", { name: /confirm booking/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/sold out/i);
    expect(onClose).not.toHaveBeenCalled();
  });

  it("prevents double submission while pending", async () => {
    const onBook = vi.fn().mockReturnValue(new Promise(() => {}));
    const user = userEvent.setup();
    render(<BookModal event={event} onClose={vi.fn()} onBook={onBook} />);

    const submit = screen.getByRole("button", { name: /confirm booking/i });
    await user.click(submit);
    await user.click(submit);

    expect(onBook).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("button", { name: /booking/i })).toBeDisabled();
  });
});
