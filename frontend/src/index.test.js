import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(process.cwd(), "src/index.css"), "utf8");

function ruleBody(selector) {
  const match = css.match(new RegExp(`${selector}\\s*\\{([\\s\\S]*?)\\}`));
  return match?.[1] ?? "";
}

describe("global keyboard focus indicator", () => {
  it("draws an outline that component box shadows cannot override", () => {
    const body = ruleBody(":focus-visible");

    expect(body).toMatch(/outline:\s*2px solid/);
    expect(body).toMatch(/outline-offset:\s*2px/);
  });
});
