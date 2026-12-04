import { DEFAULT_API_BASE_URL } from "@ove/configuration";
import { StudioApp } from "@ove/ui";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "./index.css";

const apiUrl = import.meta.env.VITE_OVE_API_URL || DEFAULT_API_BASE_URL;
const rootElement = document.getElementById("root");

if (rootElement) {
  createRoot(rootElement).render(
    <StrictMode>
      <StudioApp initialApiBaseUrl={apiUrl} runtimeLabel="Web Studio" />
    </StrictMode>,
  );
}
