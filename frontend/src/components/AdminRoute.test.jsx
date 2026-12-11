import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { useAuth } from "../context/AuthContext";
import AdminRoute from "./AdminRoute";

vi.mock("../context/AuthContext", () => ({
  useAuth: vi.fn(),
}));

function renderRoute() {
  return render(
    <MemoryRouter initialEntries={["/admin"]}>
      <Routes>
        <Route path="/login" element={<p>Login page</p>} />
        <Route element={<AdminRoute />}>
          <Route path="/admin" element={<p>Admin workspace</p>} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

describe("AdminRoute", () => {
  beforeEach(() => {
    useAuth.mockReset();
  });

  it("shows a friendly forbidden state for regular users", () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: "user", full_name: "Attendee" },
      loading: false,
    });

    renderRoute();

    expect(screen.getByText(/admin access only/i)).toBeInTheDocument();
    expect(screen.queryByText("Admin workspace")).not.toBeInTheDocument();
  });

  it("lets admins through", () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: "admin", full_name: "Admin" },
      loading: false,
    });

    renderRoute();

    expect(screen.getByText("Admin workspace")).toBeInTheDocument();
  });

  it("redirects unauthenticated visitors to login", () => {
    useAuth.mockReturnValue({ user: null, loading: false });

    renderRoute();

    expect(screen.getByText("Login page")).toBeInTheDocument();
  });
});
