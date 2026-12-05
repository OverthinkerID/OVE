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

  it("renders all studio navigation items (Integrated + Modular workspaces)", async () => {
    render(<StudioApp runtimeLabel="Test Studio" />);
    for (const route of STUDIO_ROUTES) {
      expect(screen.getByRole("button", { name: route.label })).toBeInTheDocument();
    }
    await waitFor(() => expect(fetch).toHaveBeenCalled());
  });

  it("switches between Integrated Studio and independent Modular Studio views", async () => {
    render(<StudioApp />);
    fireEvent.click(screen.getByRole("button", { name: "Mode Integrated Studio" }));
    expect(screen.getByRole("heading", { name: "Integrated Studio" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Voice Cloning Studio" }));
    expect(screen.getByRole("heading", { name: "Voice Cloning Studio" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Voice Direction" }));
    expect(screen.getByRole("heading", { name: "Voice Direction" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "OLIE Studio" }));
    expect(screen.getByRole("heading", { name: "OLIE Studio" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Audio Editor" }));
    expect(screen.getByRole("heading", { name: "Audio Editor" })).toBeInTheDocument();

    const toggleBtn = screen.getByRole("button", { name: "Toggle theme" });
    fireEvent.click(toggleBtn);
    await waitFor(() => {
      const root = document.querySelector("[data-theme]");
      expect(root?.getAttribute("data-theme")).toBe("light");
    });
  });
});
