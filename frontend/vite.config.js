import tailwindcss from "@tailwindcss/vite";
export default {
  plugins: [tailwindcss()],
  server: {
    proxy: Object.fromEntries(
      ["/api", "/admin", "/static"].map((path) => [
        path,
        process.env.API_TARGET || "http://127.0.0.1:8000",
      ]),
    ),
  },
};
