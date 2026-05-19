<template>
  <div ref="mapContainer" class="map-container"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, provide } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const props = withDefaults(defineProps<{
  center?: [number, number]
  zoom?: number
}>(), {
  center: () => [30.5, 120.5],
  zoom: 13
})

const emit = defineEmits<{
  (e: 'map-ready', map: L.Map): void
  (e: 'click', latlng: L.LatLng): void
}>()

const mapContainer = ref<HTMLElement>()
let map: L.Map | null = null

onMounted(() => {
  // 初始化地图
  map = L.map(mapContainer.value!, {
    center: props.center,
    zoom: props.zoom,
    zoomControl: false
  })

  // 添加底图
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors',
    maxZoom: 19
  }).addTo(map)

  // 地图点击事件
  map.on('click', (e) => {
    emit('click', e.latlng)
  })

  // 提供 map 实例给子组件
  provide('map', map)

  emit('map-ready', map)
})

onUnmounted(() => {
  map?.remove()
})

// 暴露给父组件的方法
defineExpose({
  getMap: () => map,
  flyTo: (latlng: L.LatLngExpression, zoom?: number) => {
    map?.flyTo(latlng, zoom)
  },
  fitBounds: (bounds: L.LatLngBoundsExpression) => {
    map?.fitBounds(bounds)
  },
  setZoom: (zoom: number) => {
    map?.setZoom(zoom)
  },
  zoomIn: () => {
    map?.zoomIn()
  },
  zoomOut: () => {
    map?.zoomOut()
  }
})
</script>

<style scoped>
.map-container {
  width: 100%;
  height: 100%;
}
</style>
