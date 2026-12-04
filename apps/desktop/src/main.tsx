import { DEFAULT_API_BASE_URL } from "@ove/configuration";
import { StudioApp } from "@ove/ui";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "./index.css";

const rootElement = document.getElementById("root");

if (rootElement) {
  createRoot(rootElement).render(
    <StrictMode>
      <StudioApp initialApiBaseUrl={DEFAULT_API_BASE_URL} runtimeLabel="Desktop Studio" />
    </StrictMode>,
  );
}
