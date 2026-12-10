import type { NextConfig } from "next";

// Adresse de l'API vue depuis le serveur Next.js.
// En local : http://localhost:8000 ; dans Docker : http://api:8000.
const API_URL = process.env.API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  // Le navigateur appelle /api/... sur le même domaine que l'interface :
  // le cookie de session reste « first-party » et il n'y a pas de CORS.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
};

export default nextConfig;
