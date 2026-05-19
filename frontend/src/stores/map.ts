// 地图状态管理

import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { LayerConfig } from '@/types/common'

export const useMapStore = defineStore('map', () => {
  const mapCenter = ref<[number, number]>([30.5, 120.5])
  const mapZoom = ref(13)
  const activeLayers = ref<string[]>(['base', 'ndvi', 'detection'])
  const layerConfigs = ref<LayerConfig[]>([
    { id: 'base', name: '底图', visible: true, opacity: 1 },
    { id: 'ndvi', name: 'NDVI图层', visible: true, opacity: 0.7 },
    { id: 'evi2', name: 'EVI2图层', visible: false, opacity: 0.7 },
    { id: 'ndwi', name: 'NDWI图层', visible: false, opacity: 0.7 },
    { id: 'detection', name: '检测结果', visible: true, opacity: 1 },
    { id: 'anomaly', name: '异常区域', visible: true, opacity: 0.6 }
  ])

  /**
   * 设置地图中心
   */
  function setMapCenter(center: [number, number]) {
    mapCenter.value = center
  }

  /**
   * 设置地图缩放
   */
  function setMapZoom(zoom: number) {
    mapZoom.value = zoom
  }

  /**
   * 切换图层可见性
   */
  function toggleLayer(layerId: string) {
    const layer = layerConfigs.value.find(l => l.id === layerId)
    if (layer) {
      layer.visible = !layer.visible

      // 更新激活图层列表
      if (layer.visible) {
        if (!activeLayers.value.includes(layerId)) {
          activeLayers.value.push(layerId)
        }
      } else {
        activeLayers.value = activeLayers.value.filter(id => id !== layerId)
      }
    }
  }

  /**
   * 设置图层透明度
   */
  function setLayerOpacity(layerId: string, opacity: number) {
    const layer = layerConfigs.value.find(l => l.id === layerId)
    if (layer) {
      layer.opacity = opacity
    }
  }

  /**
   * 重置地图视图
   */
  function resetView() {
    mapCenter.value = [30.5, 120.5]
    mapZoom.value = 13
  }

  return {
    mapCenter,
    mapZoom,
    activeLayers,
    layerConfigs,
    setMapCenter,
    setMapZoom,
    toggleLayer,
    setLayerOpacity,
    resetView
  }
})
