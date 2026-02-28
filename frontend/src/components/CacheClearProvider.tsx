'use client';

import { useCacheClear } from '@/hooks/useCacheClear';

/**
 * 缓存清除 Provider
 * 
 * 在应用启动时检查并清除过期缓存
 * 这是一个客户端组件，用于包裹应用
 */
export function CacheClearProvider({ children }: { children: React.ReactNode }) {
  useCacheClear();
  return <>{children}</>;
}

export default CacheClearProvider;
