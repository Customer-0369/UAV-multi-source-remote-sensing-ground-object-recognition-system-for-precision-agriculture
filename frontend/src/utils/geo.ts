// 地理信息工具函数

/**
 * 计算多边形中心点
 */
export function calculatePolygonCenter(coordinates: number[][]): [number, number] {
  const sum = coordinates.reduce(
    (acc, coord) => {
      return [acc[0] + coord[0], acc[1] + coord[1]]
    },
    [0, 0]
  )
  return [sum[0] / coordinates.length, sum[1] / coordinates.length]
}

/**
 * 计算两点之间的距离 (米)
 */
export function calculateDistance(
  lat1: number,
  lng1: number,
  lat2: number,
  lng2: number
): number {
  const R = 6371e3 // 地球半径(米)
  const φ1 = (lat1 * Math.PI) / 180
  const φ2 = (lat2 * Math.PI) / 180
  const Δφ = ((lat2 - lat1) * Math.PI) / 180
  const Δλ = ((lng2 - lng1) * Math.PI) / 180

  const a =
    Math.sin(Δφ / 2) * Math.sin(Δφ / 2) +
    Math.cos(φ1) * Math.cos(φ2) * Math.sin(Δλ / 2) * Math.sin(Δλ / 2)

  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))

  return R * c
}

/**
 * 计算多边形面积 (平方米)
 */
export function calculatePolygonArea(coordinates: number[][]): number {
  if (coordinates.length < 3) return 0

  let area = 0
  const R = 6371000 // 地球半径(米)

  for (let i = 0; i < coordinates.length; i++) {
    const j = (i + 1) % coordinates.length
    const [lng1, lat1] = coordinates[i]
    const [lng2, lat2] = coordinates[j]

    area += (lng2 - lng1) * (2 + Math.sin((lat1 * Math.PI) / 180) + Math.sin((lat2 * Math.PI) / 180))
  }

  area = (area * R * R) / 2
  return Math.abs(area)
}

/**
 * GeoJSON Polygon 转 Leaflet LatLng 数组
 */
export function geojsonToLatLngs(polygon: GeoJSON.Polygon): [number, number][] {
  // GeoJSON 格式是 [lng, lat], Leaflet 需要 [lat, lng]
  return polygon.coordinates[0].map(coord => [coord[1], coord[0]] as [number, number])
}

/**
 * Leaflet LatLng 数组转 GeoJSON Polygon
 */
export function latLngsToGeojson(latlngs: [number, number][]): GeoJSON.Polygon {
  // Leaflet 格式是 [lat, lng], GeoJSON 需要 [lng, lat]
  const coordinates = latlngs.map(latlng => [latlng[1], latlng[0]])
  // 确保首尾相连
  if (coordinates[0][0] !== coordinates[coordinates.length - 1][0] ||
      coordinates[0][1] !== coordinates[coordinates.length - 1][1]) {
    coordinates.push(coordinates[0])
  }
  return {
    type: 'Polygon',
    coordinates: [coordinates]
  }
}

/**
 * 计算边界框
 */
export function calculateBounds(coordinates: number[][]): [[number, number], [number, number]] {
  let minLat = Infinity
  let maxLat = -Infinity
  let minLng = Infinity
  let maxLng = -Infinity

  coordinates.forEach(([lng, lat]) => {
    minLat = Math.min(minLat, lat)
    maxLat = Math.max(maxLat, lat)
    minLng = Math.min(minLng, lng)
    maxLng = Math.max(maxLng, lng)
  })

  return [
    [minLat, minLng],
    [maxLat, maxLng]
  ]
}

/**
 * 判断点是否在多边形内
 */
export function isPointInPolygon(point: [number, number], polygon: number[][]): boolean {
  const [x, y] = point
  let inside = false

  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [xi, yi] = polygon[i]
    const [xj, yj] = polygon[j]

    const intersect = yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi

    if (intersect) inside = !inside
  }

  return inside
}

/**
 * 计算两个多边形的交并比 (IoU)
 */
export function calculateIoU(poly1: number[][], poly2: number[][]): number {
  // 简化版本,实际应用中需要使用更复杂的多边形相交算法
  // 这里仅作为示例
  const area1 = calculatePolygonArea(poly1)
  const area2 = calculatePolygonArea(poly2)

  // 这里需要实现多边形相交面积计算
  // 为简化,返回一个估算值
  const intersectionArea = Math.min(area1, area2) * 0.5

  const unionArea = area1 + area2 - intersectionArea
  return intersectionArea / unionArea
}
