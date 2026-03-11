import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  transpilePackages: ["@crypto-intel/types", "@crypto-intel/charts"],
};

export default nextConfig;

