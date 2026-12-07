import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { App } from "../App";
import { strings } from "../copy";

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

describe("App routing", () => {
  it("shows the landing page at the root path", () => {
    renderAt("/");
    expect(screen.getByRole("heading", { level: 1, name: strings.landing.heading })).toBeVisible();
  });

  it("shows the not-found page for unknown paths", () => {
    renderAt("/does-not-exist");
    expect(screen.getByRole("heading", { level: 1, name: strings.notFound.heading })).toBeVisible();
    expect(screen.getByRole("link", { name: strings.notFound.action })).toHaveAttribute(
      "href",
      "/",
    );
  });
});

describe("App shell", () => {
  it("provides a skip link and the page landmarks", () => {
    renderAt("/");
    expect(screen.getByRole("link", { name: strings.skipToContent })).toHaveAttribute(
      "href",
      "#main-content",
    );
    expect(screen.getByRole("banner")).toBeInTheDocument();
    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(screen.getByRole("contentinfo")).toBeInTheDocument();
  });
});
