const KEY = "campusbite_student";

export function getStudent() {
  try {
    return JSON.parse(localStorage.getItem(KEY) || "null");
  } catch {
    return null;
  }
}

export function setStudent(student) {
  localStorage.setItem(KEY, JSON.stringify(student));
}

export function clearStudent() {
  localStorage.removeItem(KEY);
}

async function request(path, options = {}) {
  const student = getStudent();
  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";
  const url = new URL(path, API_BASE_URL || window.location.origin);
  if (student?.id && !url.searchParams.has("student_id") && path.startsWith("/api/") && path !== "/api/session") {
    if (options.method && options.method !== "GET") {
      url.searchParams.set("student_id", student.id);
    } else if (!options.method || options.method === "GET") {
      url.searchParams.set("student_id", student.id);
    }
  }
  const res = await fetch(url.toString(), {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : detail?.message || data?.error || `Request failed (${res.status})`;
    const error = new Error(message);
    error.status = res.status;
    error.payload = data;
    throw error;
  }
  return data;
}

export const api = {
  health: () => request("/api/health"),
  mcp: () => request("/api/mcp/status"),
  session: (body) => request("/api/session", { method: "POST", body: JSON.stringify(body) }),
  groups: () => request("/api/groups"),
  createGroup: (body) => request("/api/groups", { method: "POST", body: JSON.stringify(body) }),
  joinGroup: (body) => request("/api/groups/join", { method: "POST", body: JSON.stringify(body) }),
  group: (code) => request(`/api/groups/${code}`),
  patchMe: (code, body) => request(`/api/groups/${code}/me`, { method: "PATCH", body: JSON.stringify(body) }),
  restaurants: (params = "") => request(`/api/restaurants${params}`),
  restaurant: (id, params = "") => request(`/api/restaurants/${id}${params}`),
  selectRestaurant: (code, id) => request(`/api/groups/${code}/restaurant/${id}`, { method: "POST" }),
  addCart: (code, body) => request(`/api/groups/${code}/cart`, { method: "POST", body: JSON.stringify(body) }),
  patchCart: (code, lineId, body) =>
    request(`/api/groups/${code}/cart/${lineId}`, { method: "PATCH", body: JSON.stringify(body) }),
  optimize: (code, apply = false) =>
    request(`/api/groups/${code}/optimize?apply=${apply}`, { method: "POST" }),
  coupons: (code) => request(`/api/groups/${code}/coupons`),
  place: (code, body) => request(`/api/groups/${code}/place`, { method: "POST", body: JSON.stringify(body) }),
  track: (code) => request(`/api/groups/${code}/track`),
  assistant: (body) => request("/api/assistant", { method: "POST", body: JSON.stringify(body) }),
  survey: (body) => request("/api/survey", { method: "POST", body: JSON.stringify(body) }),
  surveyMeta: () => request("/api/survey"),
};
