import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import RootLayout from "./layout";

describe("layout base", () => {
  it("declara el idioma es-CL en el documento", () => {
    const html = renderToStaticMarkup(
      <RootLayout>
        <p>contenido</p>
      </RootLayout>,
    );

    expect(html).toMatch(/^<html lang="es-CL">/);
    expect(html).toContain("<p>contenido</p>");
  });
});
