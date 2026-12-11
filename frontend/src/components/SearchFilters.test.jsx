import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import SearchFilters from "./SearchFilters";

describe("SearchFilters", () => {
  it("emits only populated filters", async () => {
    const onSearch = vi.fn();
    const user = userEvent.setup();
    render(<SearchFilters onSearch={onSearch} onClear={vi.fn()} />);

    await user.type(screen.getByLabelText("Name"), "Jazz");
    await user.type(screen.getByLabelText("Venue"), "Blue Hall");
    await user.selectOptions(screen.getByLabelText("Category"), "concert");
    await user.type(screen.getByLabelText("Max price"), "100");
    await user.click(screen.getByRole("button", { name: /apply filters/i }));

    expect(onSearch).toHaveBeenCalledWith({
      name: "Jazz",
      venue: "Blue Hall",
      category: "concert",
      max_price: "100",
    });
  });

  it("clears every field and notifies the parent", async () => {
    const onClear = vi.fn();
    const user = userEvent.setup();
    render(<SearchFilters onSearch={vi.fn()} onClear={onClear} />);

    const name = screen.getByLabelText("Name");
    await user.type(name, "Jazz");
    await user.click(screen.getByRole("button", { name: /clear filters/i }));

    expect(name).toHaveValue("");
    expect(onClear).toHaveBeenCalledTimes(1);
  });

  it("rejects an inverted price range without emitting", async () => {
    const onSearch = vi.fn();
    const user = userEvent.setup();
    render(<SearchFilters onSearch={onSearch} onClear={vi.fn()} />);

    await user.type(screen.getByLabelText("Min price"), "100");
    await user.type(screen.getByLabelText("Max price"), "50");
    await user.click(screen.getByRole("button", { name: /apply filters/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/minimum price/i);
    expect(onSearch).not.toHaveBeenCalled();
  });

  it("rejects an inverted date range without emitting", async () => {
    const onSearch = vi.fn();
    const user = userEvent.setup();
    render(<SearchFilters onSearch={onSearch} onClear={vi.fn()} />);

    await user.type(screen.getByLabelText("From date"), "2026-12-20");
    await user.type(screen.getByLabelText("To date"), "2026-12-10");
    await user.click(screen.getByRole("button", { name: /apply filters/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/start date/i);
    expect(onSearch).not.toHaveBeenCalled();
  });
});
