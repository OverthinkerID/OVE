import { STUDIO_ROUTES } from "@ove/configuration";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { StudioApp } from "./App";

describe("StudioApp", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new Error("Offline in unit test")),
    );
  });

  it("renders all 9 required studio navigation items", async () => {
    render(<StudioApp runtimeLabel="Test Studio" />);
    for (const route of STUDIO_ROUTES) {
      expect(screen.getByRole("button", { name: route.label })).toBeInTheDocument();
    }
    await waitFor(() => expect(fetch).toHaveBeenCalled());
  });

  it("switches views and toggles theme without losing state", async () => {
    render(<StudioApp />);
    fireEvent.click(screen.getByRole("button", { name: "Projects" }));
    expect(screen.getByRole("heading", { name: "Projects" })).toBeInTheDocument();

    const toggleBtn = screen.getByRole("button", { name: "Toggle theme" });
    fireEvent.click(toggleBtn);
    await waitFor(() => {
      const root = document.querySelector("[data-theme]");
      expect(root?.getAttribute("data-theme")).toBe("light");
    });
  });
});
