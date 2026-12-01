import axios from "axios";

const api = axios.create({ baseURL: "/api" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401 && !err.config.url.includes("/auth/login")) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

/** Turn any API error into a readable string (handles the standardized error body). */
export function errorMessage(err) {
  const body = err.response?.data;
  if (body?.error) {
    const d = body.error.details;
    return Array.isArray(d) && d.length ? d.map((x) => `${x.field}: ${x.message}`).join("; ") : body.error.message;
  }
  return err.message || "Something went wrong";
}

export default api;
