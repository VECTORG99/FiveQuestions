import type { Metadata, Viewport } from "next";

import { ProveedorDeViaje } from "@/estado/ProveedorDeViaje";

import "@/estilos/tokens.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "FiveQuestions · Valdivia",
  description: "Responde cinco preguntas y recibe un itinerario por día para Valdivia.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#00796F", // --color-rio: los metadatos no leen variables CSS
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es-CL">
      <body>
        <ProveedorDeViaje>{children}</ProveedorDeViaje>
      </body>
    </html>
  );
}
