/**
 * 缓存清除 Hook
 * 
 * 应用启动时检查版本号，如果版本变化则清除本地缓存
 * 确保前端代码更新后能使用最新的数据格式
 */

import { useEffect } from 'react';

// 当前缓存版本号，每次重大更新时递增
const CURRENT_CACHE_VERSION = '1.0.0';
const VERSION_KEY = 'app_cache_version';

// 需要清除的 localStorage 键
const LOCAL_STORAGE_KEYS_TO_CLEAR = [
  'company_search_history',
  // 可以添加其他需要清除的 localStorage 键
];

// 需要清除的 sessionStorage 键
const SESSION_STORAGE_KEYS_TO_CLEAR = [
  'search_session_id',
  // 可以添加其他需要清除的 sessionStorage 键
];

/**
 * 清除所有本地缓存
 */
function clearAllCaches(): void {
  if (typeof window === 'undefined') return;

  console.log('[CacheClear] 清除本地缓存...');

  // 清除 localStorage
  LOCAL_STORAGE_KEYS_TO_CLEAR.forEach(key => {
    try {
      localStorage.removeItem(key);
      console.log(`[CacheClear] 已清除 localStorage: ${key}`);
    } catch (error) {
      console.error(`[CacheClear] 清除 localStorage 失败: ${key}`, error);
    }
  });

  // 清除 sessionStorage
  SESSION_STORAGE_KEYS_TO_CLEAR.forEach(key => {
    try {
      sessionStorage.removeItem(key);
      console.log(`[CacheClear] 已清除 sessionStorage: ${key}`);
    } catch (error) {
      console.error(`[CacheClear] 清除 sessionStorage 失败: ${key}`, error);
    }
  });

  console.log('[CacheClear] 缓存清除完成');
}

/**
 * 检查并清除缓存（如果版本有变化）
 */
function checkAndClearCache(): void {
  if (typeof window === 'undefined') return;

  try {
    const storedVersion = localStorage.getItem(VERSION_KEY);

    if (storedVersion !== CURRENT_CACHE_VERSION) {
      console.log(`[CacheClear] 版本变化: ${storedVersion} -> ${CURRENT_CACHE_VERSION}`);
      clearAllCaches();
      
      // 更新版本号
      localStorage.setItem(VERSION_KEY, CURRENT_CACHE_VERSION);
      console.log(`[CacheClear] 已更新版本号: ${CURRENT_CACHE_VERSION}`);
    } else {
      console.log(`[CacheClear] 版本一致 (${CURRENT_CACHE_VERSION})，无需清除缓存`);
    }
  } catch (error) {
    console.error('[CacheClear] 检查缓存版本失败:', error);
  }
}

/**
 * 强制清除所有缓存（用于手动清除）
 */
export function forceClearAllCaches(): void {
  clearAllCaches();
  if (typeof window !== 'undefined') {
    localStorage.setItem(VERSION_KEY, CURRENT_CACHE_VERSION);
  }
}

/**
 * 缓存清除 Hook
 * 在组件挂载时检查并清除过期缓存
 */
export function useCacheClear(): void {
  useEffect(() => {
    checkAndClearCache();
  }, []);
}

export default useCacheClear;
