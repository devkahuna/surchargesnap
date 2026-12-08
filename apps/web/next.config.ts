import type { NextConfig } from "next";

// Server-side proxy target for /api/v1. Local dev uses 127.0.0.1:8000. On Fly, set API_INTERNAL_URL
// to the API's public hostname (https://api.surchargesnap.xyz) via apps/web/fly.toml, or to the
// private address (http://surchargesnap.internal:8080) once machines stay up and uvicorn binds ::.
// It is read at build time.
const apiTarget = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  allowedDevOrigins: ["*.e2b.app", "localhost", "127.0.0.1"],
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${apiTarget}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
