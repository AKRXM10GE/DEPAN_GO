import React from "react";
import { createRoot } from "react-dom/client";
import App from "./app/App.jsx";
import "./styles/styles.css";
import "./styles/theme-pro.css";
import "./styles/theme-light-auto.css";
import "./styles/theme-light.css";

// Version 1 = thème sombre (/ ou /v1) · Version 2 = thème clair (/v2)
const isV2 = window.location.pathname.startsWith("/v2");
export const THEME = isV2 ? "light" : "dark";
document.documentElement.dataset.theme = isV2 ? "light" : "dark";
document.querySelector('meta[name="theme-color"]')?.setAttribute("content", isV2 ? "#FFFFFF" : "#0A0D12");

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
