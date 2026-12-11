/**
 * Central fetch wrapper.
 *
 * Keeping URL building, bearer injection, and error normalization in one place
 * means pages never parse response bodies or duplicate auth headers.
 */
export const TOKEN_STORAGE_KEY = "eventide_token";
export const UNAUTHORIZED_EVENT = "eventide:unauthorized";

const API_BASE = import.meta.env.VITE_API_URL ?? "";

let tokenGetter = () => localStorage.getItem(TOKEN_STORAGE_KEY);

export function setTokenGetter(getter) {
  tokenGetter = typeof getter === "function" ? getter : () => null;
}

export class ApiError extends Error {
  constructor(message, status = 0, body = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

function extractDetail(body, status) {
  if (body && typeof body === "object") {
    if (typeof body.detail === "string") {
      return body.detail;
    }
    if (Array.isArray(body.detail)) {
      const messages = body.detail
        .map((item) => (typeof item === "string" ? item : item?.msg))
        .filter(Boolean);
      if (messages.length) {
        return messages.join("; ");
      }
    }
  }
  return `Request failed with status ${status}`;
}

async function parseBody(response) {
  if (response.status === 204) {
    return null;
  }
  const text = await response.text();
  if (!text) {
    return null;
  }
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

export async function request(path, options = {}) {
  const { method = "GET", body, token, headers = {}, signal } = options;
  const authToken = token ?? tokenGetter();
  const requestHeaders = { Accept: "application/json", ...headers };

  if (body !== undefined) {
    requestHeaders["Content-Type"] = "application/json";
  }
  if (authToken) {
    requestHeaders.Authorization = `Bearer ${authToken}`;
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: requestHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error?.name === "AbortError") {
      throw error;
    }
    throw new ApiError(
      "Unable to reach the server. Check your connection and try again.",
    );
  }

  const data = await parseBody(response);

  if (response.status === 401 && typeof window !== "undefined") {
    window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
  }

  if (!response.ok) {
    throw new ApiError(extractDetail(data, response.status), response.status, data);
  }

  return data;
}

export const api = {
  get: (path, options) => request(path, { ...options, method: "GET" }),
  post: (path, body, options) => request(path, { ...options, method: "POST", body }),
  put: (path, body, options) => request(path, { ...options, method: "PUT", body }),
  del: (path, options) => request(path, { ...options, method: "DELETE" }),
};
