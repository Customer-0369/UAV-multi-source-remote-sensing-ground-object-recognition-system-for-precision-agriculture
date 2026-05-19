/**
 * 数据缓存 Composable
 * 提供数据缓存、过期管理等功能
 */
import { ref } from 'vue'

interface CacheItem<T> {
  data: T
  timestamp: number
  expiresIn: number // 过期时间（毫秒）
}

interface CacheOptions {
  expiresIn?: number // 默认过期时间（毫秒），默认5分钟
  maxSize?: number // 最大缓存数量，默认50
}

/**
 * 使用数据缓存
 */
export function useDataCache<T = any>(options: CacheOptions = {}) {
  const { expiresIn = 5 * 60 * 1000, maxSize = 50 } = options

  const cache = ref<Map<string, CacheItem<T>>>(new Map())
  const cacheKeys = ref<string[]>([]) // 用于LRU淘汰

  /**
   * 设置缓存
   */
  const set = (key: string, data: T, customExpiresIn?: number) => {
    const now = Date.now()
    const expires = customExpiresIn || expiresIn

    // 如果缓存已满，删除最旧的项
    if (cache.value.size >= maxSize && !cache.value.has(key)) {
      const oldestKey = cacheKeys.value.shift()
      if (oldestKey) {
        cache.value.delete(oldestKey)
      }
    }

    // 更新缓存
    cache.value.set(key, {
      data: data as any,
      timestamp: now,
      expiresIn: expires
    })

    // 更新键列表（LRU）
    const keyIndex = cacheKeys.value.indexOf(key)
    if (keyIndex > -1) {
      cacheKeys.value.splice(keyIndex, 1)
    }
    cacheKeys.value.push(key)
  }

  /**
   * 获取缓存
   */
  const get = (key: string): T | null => {
    const item = cache.value.get(key)
    if (!item) return null

    const now = Date.now()
    const isExpired = now - item.timestamp > item.expiresIn

    if (isExpired) {
      // 缓存已过期，删除
      cache.value.delete(key)
      const keyIndex = cacheKeys.value.indexOf(key)
      if (keyIndex > -1) {
        cacheKeys.value.splice(keyIndex, 1)
      }
      return null
    }

    // 更新访问顺序（LRU）
    const keyIndex = cacheKeys.value.indexOf(key)
    if (keyIndex > -1) {
      cacheKeys.value.splice(keyIndex, 1)
      cacheKeys.value.push(key)
    }

    return item.data as any
  }

  /**
   * 检查缓存是否存在且未过期
   */
  const has = (key: string): boolean => {
    return get(key) !== null
  }

  /**
   * 删除缓存
   */
  const remove = (key: string) => {
    cache.value.delete(key)
    const keyIndex = cacheKeys.value.indexOf(key)
    if (keyIndex > -1) {
      cacheKeys.value.splice(keyIndex, 1)
    }
  }

  /**
   * 清空所有缓存
   */
  const clear = () => {
    cache.value.clear()
    cacheKeys.value = []
  }

  /**
   * 获取缓存统计信息
   */
  const getStats = () => {
    return {
      size: cache.value.size,
      maxSize,
      keys: Array.from(cache.value.keys())
    }
  }

  /**
   * 清理过期缓存
   */
  const cleanExpired = () => {
    const now = Date.now()
    const expiredKeys: string[] = []

    cache.value.forEach((item, key) => {
      if (now - item.timestamp > item.expiresIn) {
        expiredKeys.push(key)
      }
    })

    expiredKeys.forEach(key => remove(key))

    return expiredKeys.length
  }

  /**
   * 获取或设置缓存（如果不存在则执行fetcher）
   */
  const getOrFetch = async (
    key: string,
    fetcher: () => Promise<T>,
    customExpiresIn?: number
  ): Promise<T> => {
    // 先尝试从缓存获取
    const cached = get(key)
    if (cached !== null) {
      return cached
    }

    // 缓存不存在，执行fetcher
    const data = await fetcher()
    set(key, data, customExpiresIn)
    return data
  }

  return {
    cache,
    set,
    get,
    has,
    remove,
    clear,
    getStats,
    cleanExpired,
    getOrFetch
  }
}

/**
 * 任务数据缓存（单例）
 */
const missionDataCache = useDataCache({
  expiresIn: 10 * 60 * 1000, // 10分钟
  maxSize: 20
})

export function useMissionDataCache() {
  return missionDataCache
}
