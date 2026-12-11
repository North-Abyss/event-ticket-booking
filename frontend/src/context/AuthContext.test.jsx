import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "../api/client";
import { AuthProvider, useAuth } from "./AuthContext";

vi.mock("../api/client", () => ({
  TOKEN_STORAGE_KEY: "eventide_token",
  UNAUTHORIZED_EVENT: "eventide:unauthorized",
  api: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

function Probe() {
  const { user, loading, login, logout } = useAuth();
  return (
    <div>
      <p>{loading ? "loading" : "ready"}</p>
      <p>{user ? `${user.full_name} (${user.role})` : "anonymous"}</p>
      <button onClick={() => login("ada@example.com", "S3curePass!")}>Login</button>
      <button onClick={logout}>Logout</button>
    </div>
  );
}

function renderAuth() {
  return render(
    <AuthProvider>
      <Probe />
    </AuthProvider>,
  );
}

describe("AuthProvider", () => {
  beforeEach(() => {
    api.get.mockReset();
    api.post.mockReset();
  });

  it("starts anonymous when no token is stored", async () => {
    renderAuth();

    expect(await screen.findByText("ready")).toBeInTheDocument();
    expect(screen.getByText("anonymous")).toBeInTheDocument();
    expect(api.get).not.toHaveBeenCalled();
  });

  it("restores a saved session through /api/auth/me", async () => {
    localStorage.setItem("eventide_token", "saved-token");
    api.get.mockResolvedValue({
      id: 1,
      full_name: "Ada Lovelace",
      role: "user",
    });

    renderAuth();

    expect(await screen.findByText("Ada Lovelace (user)")).toBeInTheDocument();
    expect(api.get).toHaveBeenCalledWith("/api/auth/me", { token: "saved-token" });
  });

  it("clears an invalid saved session", async () => {
    localStorage.setItem("eventide_token", "expired-token");
    api.get.mockRejectedValue(new Error("expired"));

    renderAuth();

    expect(await screen.findByText("anonymous")).toBeInTheDocument();
    expect(localStorage.getItem("eventide_token")).toBeNull();
  });

  it("logs in, persists the token, and exposes the user", async () => {
    api.post.mockResolvedValue({
      access_token: "new-token",
      token_type: "bearer",
      user: { id: 2, full_name: "Grace Hopper", role: "user" },
    });
    const user = userEvent.setup();
    renderAuth();

    await user.click(await screen.findByRole("button", { name: "Login" }));

    expect(await screen.findByText("Grace Hopper (user)")).toBeInTheDocument();
    expect(api.post).toHaveBeenCalledWith("/api/auth/login", {
      email: "ada@example.com",
      password: "S3curePass!",
    });
    expect(localStorage.getItem("eventide_token")).toBe("new-token");
  });

  it("logs out when a request reports 401", async () => {
    localStorage.setItem("eventide_token", "saved-token");
    api.get.mockResolvedValue({ id: 1, full_name: "Ada Lovelace", role: "user" });
    renderAuth();
    await screen.findByText("Ada Lovelace (user)");

    window.dispatchEvent(new Event("eventide:unauthorized"));

    await waitFor(() => expect(screen.getByText("anonymous")).toBeInTheDocument());
    expect(localStorage.getItem("eventide_token")).toBeNull();
  });
});
