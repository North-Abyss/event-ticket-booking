import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { useAuth } from "../context/AuthContext";
import Register from "./Register";

vi.mock("../context/AuthContext", () => ({
  useAuth: vi.fn(),
}));

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/register"]}>
      <Register />
    </MemoryRouter>,
  );
}

async function fill(user, overrides = {}) {
  const values = {
    "Full name": "Ada Lovelace",
    Email: "ada@example.com",
    Password: "S3curePass!",
    "Confirm password": "S3curePass!",
    ...overrides,
  };
  for (const [label, value] of Object.entries(values)) {
    const field = screen.getByLabelText(label);
    await user.clear(field);
    if (value) {
      await user.type(field, value);
    }
  }
}

describe("Register", () => {
  beforeEach(() => {
    useAuth.mockReturnValue({
      user: null,
      loading: false,
      register: vi.fn().mockResolvedValue(undefined),
    });
  });

  it("rejects a short password", async () => {
    const user = userEvent.setup();
    renderPage();

    await fill(user, { Password: "short", "Confirm password": "short" });
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/at least 8 characters/i);
    expect(useAuth().register).not.toHaveBeenCalled();
  });

  it("rejects mismatched passwords", async () => {
    const user = userEvent.setup();
    renderPage();

    await fill(user, { "Confirm password": "DifferentPass1!" });
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/passwords do not match/i);
  });

  it("registers and auto-logs in with a valid form", async () => {
    const register = vi.fn().mockResolvedValue(undefined);
    useAuth.mockReturnValue({ user: null, loading: false, register });
    const user = userEvent.setup();
    renderPage();

    await fill(user);
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(register).toHaveBeenCalledWith({
      full_name: "Ada Lovelace",
      email: "ada@example.com",
      password: "S3curePass!",
    });
  });
});
