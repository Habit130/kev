import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactCompiler: true,
  devIndicators: false,
  // Next dev only trusts the hostname it was started with (localhost); without this,
  // opening the app via 127.0.0.1 renders the SSR HTML but never hydrates (no errors, buttons dead).
  allowedDevOrigins: ["127.0.0.1"],
  // The Kev runtime (KEV_API) is reached through the /kev route handler (src/app/kev/[...path]/route.ts),
  // which adds the runtime's bearer key server-side; a rewrite could not.
};

export default nextConfig;
