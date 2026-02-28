import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // 开发环境使用 CORS 代理已配置在 package.json 中
  // 或者通过环境变量 API_BASE_URL 直接访问后端
};

export default nextConfig;
