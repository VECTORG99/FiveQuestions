import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Imagen de contenedor mínima para Docker Compose (#9).
  output: "standalone",
  reactStrictMode: true,
  poweredByHeader: false,
};

export default nextConfig;
