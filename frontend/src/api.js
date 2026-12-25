import { useEffect, useState } from "react";
let tokens, renewing;
export function session(next) {
  tokens = next;
  window.dispatchEvent(new Event("session"));
}
export const signedIn = () => Boolean(tokens);
export async function api(path, method = "GET", payload, retry = true) {
  const auth = tokens;
  const response = await fetch("/api/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(auth ? { Authorization: "Bearer " + auth.access } : {}),
    },
    body: JSON.stringify(payload),
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (response.ok && data) return data;
  if (response.status === 401 && auth && retry) {
    if (tokens === auth) {
      renewing ??= api("refresh/", "POST", { refresh: auth.refresh }, false)
        .then((next) => {
          if (tokens === auth) tokens = next;
        })
        .catch(() => {
          if (tokens === auth) session(null);
          throw Error("Session expired. Please log in again.");
        })
        .finally(() => (renewing = null));
      await renewing;
    }
    return api(path, method, payload, false);
  }
  throw Error(
    data
      ? Object.entries(data)
          .map(([key, value]) => (key === "detail" ? "" : key + " — ") + value)
          .join(" ")
      : "Service unavailable. Please try again.",
  );
}
export async function logout() {
  const refresh = tokens?.refresh;
  session(null);
  if (refresh) await api("logout/", "POST", { refresh }, false).catch(() => {});
}
export function useData(path) {
  const [state, set] = useState({});
  useEffect(() => {
    let live = true;
    if (!path) return;
    const delay = setTimeout(
      () =>
        api(path)
          .then((data) => {
            if (live) set({ path, data });
          })
          .catch((e) => {
            if (live) set({ path, error: e.message });
          }),
      150,
    );
    return () => {
      live = false;
      clearTimeout(delay);
    };
  }, [path]);
  return state.path === path ? state : {};
}
