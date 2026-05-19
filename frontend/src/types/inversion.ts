// 反演相关类型定义

export interface SpectralIndex {
  mean: number
  std: number
  min: number
  max: number
  raster_url: string
  thumbnail_url: string
}

export interface InversionResult {
  mission_id: string
  computed_at: string
  indices: {
    ndvi?: SpectralIndex
    evi2?: SpectralIndex
    ndwi?: SpectralIndex
    savi?: SpectralIndex
  }
  anomaly_regions: AnomalyRegion[]
}

export interface AnomalyRegion {
  anomaly_id: string
  geometry: GeoJSON.Polygon
  parameter: string
  severity: number
  area_hectares: number
  mean_value: number
  z_score: number
}

export interface CalculateIndicesRequest {
  mission_id: string
  multispectral_image_id: string
  indices: string[]
  output_format?: 'geotiff' | 'png'
}
