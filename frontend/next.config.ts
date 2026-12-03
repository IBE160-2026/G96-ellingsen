import type { NextConfig } from "next";

// AD-11: én origin. Nettleseren kaller bare relative /api/*, og Next sender
// dem videre til backend. Port og frist er konstanter her, ingen miljøvariabler.
const nextConfig: NextConfig = {
  // next dev skriver ellers AGENTS.md på nytt når den oppdager en KI-agent.
  agentRules: false,
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: "http://127.0.0.1:8000/api/:path*",
      },
    ];
  },
  experimental: {
    proxyTimeout: 130000,
    agentUpgrade: false,
    // Over backendgrensen på 10 MB pluss multipart-overhead, ellers avkorter
    // proxyen kroppen ved 10 485 760 byte (beslutningsloggen 2026-12-03).
    proxyClientMaxBodySize: 11 * 1024 * 1024,
  },
};

export default nextConfig;
