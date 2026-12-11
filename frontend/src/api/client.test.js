import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, api, setTokenGetter } from "./client";

function jsonResponse(body, options = {}) {
  return new Response(JSON.stringify(body), {
    status: options.status ?? 200,
    headers: { "Content-Type": "application/json" },
    ...options,
  });
}

describe("api client", () => {
  beforeEach(() => {
    setTokenGetter(() => null);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("attaches the bearer token and parses JSON", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse([{ id: 1 }]));
    vi.stubGlobal("fetch", fetchMock);

    const result = await api.get("/api/events", { token: "abc123" });

    expect(result).toEqual([{ id: 1 }]);
    const [, options] = fetchMock.mock.calls[0];
    expect(options.headers.Authorization).toBe("Bearer abc123");
    expect(options.method).toBe("GET");
  });

  it("sends JSON bodies for mutations", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ id: 9 }, { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);

    await api.post("/api/events/9/book", { tickets: 2 }, { token: "abc123" });

    const [, options] = fetchMock.mock.calls[0];
    expect(options.method).toBe("POST");
    expect(options.body).toBe(JSON.stringify({ tickets: 2 }));
    expect(options.headers["Content-Type"]).toBe("application/json");
  });

  it("throws a friendly ApiError for string details", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "This event is sold out" }, { status: 409 })),
    );

    await expect(api.get("/api/events")).rejects.toMatchObject({
      message: "This event is sold out",
      status: 409,
    });
  });

  it("flattens FastAPI validation details into one message", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            detail: [
              { loc: ["body", "tickets"], msg: "Input should be greater than 0" },
              { loc: ["body", "tickets"], msg: "Input should be a valid integer" },
            ],
          },
          { status: 422 },
        ),
      ),
    );

    await expect(api.get("/api/events")).rejects.toThrow(
      /greater than 0.*valid integer/i,
    );
  });

  it("reports network failures without leaking a raw TypeError", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

    await expect(api.get("/api/events")).rejects.toEqual(
      expect.objectContaining({
        name: "ApiError",
        message: expect.stringMatching(/unable to reach the server/i),
      }),
    );
  });

  it("emits an unauthorized event on 401 responses", async () => {
    const listener = vi.fn();
    window.addEventListener("eventide:unauthorized", listener);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "Could not validate credentials" }, { status: 401 })),
    );

    await expect(api.get("/api/auth/me")).rejects.toBeInstanceOf(ApiError);

    expect(listener).toHaveBeenCalledTimes(1);
    window.removeEventListener("eventide:unauthorized", listener);
  });
});
