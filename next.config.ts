import type { NextConfig } from "next";

const securityHeaders = [
  { key: "Strict-Transport-Security", value: "max-age=31536000; includeSubDomains" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "SAMEORIGIN" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
];

// Static files are not fingerprinted, so cache them for a week (a month for the tour media) and let browsers reuse them.
const cache = (maxAge: number) => [{ key: "Cache-Control", value: `public, max-age=${maxAge}, stale-while-revalidate=86400` }];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  images: {
    qualities: [55, 60, 75],
    minimumCacheTTL: 2592000,
    // Every picture in public/, as by default; those of the 3D tour have a version behind the question mark.
    localPatterns: [{ pathname: "**", search: "" }, { pathname: "/tour3d/film/**" }],
  },
  async redirects() {
    // Earlier paths of the project site (kept so old links keep working).
    return [
      { source: "/projects/alis-twin-tower", destination: "/alistwintower", permanent: true },
      { source: "/projects/alis-twin-tower/:type", destination: "/alistwintower/apartments/:type", permanent: true },
      { source: "/alis-twin-tower", destination: "/alistwintower", permanent: true },
      { source: "/alis-twin-tower/:path*", destination: "/alistwintower/:path*", permanent: true },
      // Type A is the 3D tour page itself.
      { source: "/alistwintower/apartments/3d-tour/type-a", destination: "/alistwintower/apartments/3d-tour", permanent: true },
    ];
  },
  async headers() {
    const week = 604800;
    return [
      { source: "/(.*)", headers: securityHeaders },
      ...["hero", "photos", "plans", "renders", "rooms", "amenities", "brand", "og"].map((d) => ({ source: `/${d}/:path*`, headers: cache(week) })),
      // The films and the files of the free walk carry a version in their address (src/lib/tour3d-media.json).
      ...["media", "film", "walk"].map((d) => ({ source: `/tour3d/${d}/:path*`, headers: cache(2592000) })),
      { source: "/tour3d/:file(tour\\.js|pano\\.js|tour\\.css)", headers: cache(3600) },
    ];
  },
};

export default nextConfig;
