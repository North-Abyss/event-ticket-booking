import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { useAuth } from "../context/AuthContext";
import Login from "./Login";

vi.mock("../context/AuthContext", () => ({
  useAuth: vi.fn(),
}));

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/login"]}>
      <Login />
    </MemoryRouter>,
  );
}

describe("Login", () => {
  beforeEach(() => {
    useAuth.mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn().mockResolvedValue(undefined),
    });
  });

  it("requires both credentials before submitting", async () => {
    const user = userEvent.setup();
    renderPage();

    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/email and password/i);
    expect(useAuth().login).not.toHaveBeenCalled();
  });

  it("fills the seeded demo admin credentials for reviewers", async () => {
    const user = userEvent.setup();
    renderPage();

    await user.click(screen.getByRole("button", { name: /use demo admin/i }));

    expect(screen.getByLabelText(/email/i)).toHaveValue("admin@eventide.dev");
    expect(screen.getByLabelText(/password/i)).toHaveValue("AdminPass123!");
  });

  it("signs in with the demo admin account", async () => {
    const login = vi.fn().mockResolvedValue(undefined);
    useAuth.mockReturnValue({ user: null, loading: false, login });
    const user = userEvent.setup();
    renderPage();

    await user.click(screen.getByRole("button", { name: /use demo admin/i }));
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(login).toHaveBeenCalledWith("admin@eventide.dev", "AdminPass123!");
  });

  it("shows the server error when login fails", async () => {
    const login = vi.fn().mockRejectedValue(new Error("Invalid email or password"));
    useAuth.mockReturnValue({ user: null, loading: false, login });
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByLabelText(/email/i), "ada@example.com");
    await user.type(screen.getByLabelText(/password/i), "wrong-password");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/invalid email or password/i);
  });
});
