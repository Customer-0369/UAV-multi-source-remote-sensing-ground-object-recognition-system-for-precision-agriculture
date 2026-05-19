/**
 * 图表管理 Composable
 * 提供图表初始化、更新、销毁等功能，支持懒加载和防抖
 */
import { ref, onUnmounted, nextTick } from 'vue'
import type { Ref } from 'vue'
import * as echarts from 'echarts'
import type { ECharts, EChartsOption } from 'echarts'
import { formatPercent, calibrateVegetationIndexValue } from '@/utils/format'

// 防抖函数
function debounce<T extends (...args: any[]) => any>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: ReturnType<typeof setTimeout> | null = null
  return function (this: any, ...args: Parameters<T>) {
    if (timeout) clearTimeout(timeout)
    timeout = setTimeout(() => func.apply(this, args), wait)
  }
}

/**
 * 使用 ECharts 图表
 */
export function useChart(containerRef: Ref<HTMLElement | undefined>) {
  const chart = ref<ECharts | null>(null)
  const isInitialized = ref(false)
  const isLoading = ref(false)

  // 初始化图表
  const initChart = () => {
    if (!containerRef.value || chart.value) return

    try {
      chart.value = echarts.init(containerRef.value)
      isInitialized.value = true

      // 监听窗口大小变化（防抖）
      const resizeHandler = debounce(() => {
        chart.value?.resize()
      }, 300)

      window.addEventListener('resize', resizeHandler)

      // 清理函数
      onUnmounted(() => {
        window.removeEventListener('resize', resizeHandler)
        if (chart.value) {
          chart.value.dispose()
          chart.value = null
          isInitialized.value = false
        }
      })
    } catch (error) {
      console.error('图表初始化失败:', error)
    }
  }

  // 更新图表配置（防抖）
  const updateChart = debounce((option: EChartsOption) => {
    if (!chart.value) {
      // 如果图表未初始化，延迟初始化
      nextTick(() => {
        initChart()
        if (chart.value) {
          chart.value.setOption(option)
        }
      })
      return
    }

    try {
      chart.value.setOption(option, true) // notMerge = true，完全替换配置
    } catch (error) {
      console.error('图表更新失败:', error)
    }
  }, 200)

  // 显示加载状态
  const showLoading = (text: string = '加载中...') => {
    if (chart.value) {
      isLoading.value = true
      chart.value.showLoading('default', {
        text,
        color: '#409eff',
        textColor: '#000',
        maskColor: 'rgba(255, 255, 255, 0.8)',
        zlevel: 0
      })
    }
  }

  // 隐藏加载状态
  const hideLoading = () => {
    if (chart.value) {
      isLoading.value = false
      chart.value.hideLoading()
    }
  }

  // 清空图表
  const clearChart = () => {
    if (chart.value) {
      chart.value.clear()
    }
  }

  // 销毁图表
  const disposeChart = () => {
    if (chart.value) {
      chart.value.dispose()
      chart.value = null
      isInitialized.value = false
    }
  }

  // 调整图表大小
  const resizeChart = () => {
    chart.value?.resize()
  }

  return {
    chart,
    isInitialized,
    isLoading,
    initChart,
    updateChart,
    showLoading,
    hideLoading,
    clearChart,
    disposeChart,
    resizeChart
  }
}

/**
 * 检测类别分布饼图配置
 */
export function getDetectionPieOption(
  classDistribution: Record<string, number>,
  translateFn: (name: string) => string
): EChartsOption {
  const data = Object.entries(classDistribution).map(([name, value]) => ({
    name: translateFn(name),
    value,
    percentageText: formatPercent(value, 3)
  }))

  if (data.length === 0) {
    return {
      title: {
        text: '暂无检测数据',
        left: 'center',
        top: 'center',
        textStyle: {
          color: '#909399',
          fontSize: 14,
          fontWeight: 'normal'
        }
      },
      graphic: {
        type: 'text',
        left: 'center',
        top: '55%',
        style: {
          text: '请选择任务并加载数据',
          fontSize: 12,
          fill: '#c0c4cc'
        }
      }
    }
  }

  return {
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => `检测类别 <br/>${params.name}: ${params.data.percentageText}`,
      backgroundColor: 'rgba(50, 50, 50, 0.9)',
      borderColor: '#333',
      borderWidth: 0,
      textStyle: {
        color: '#fff'
      }
    },
    legend: {
      orient: 'vertical',
      left: 'left',
      top: 'middle',
      data: data.map(d => d.name),
      textStyle: {
        fontSize: 12
      }
    },
    series: [
      {
        name: '检测类别',
        type: 'pie',
        radius: ['40%', '70%'],
        center: ['60%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: true,
          formatter: (params: any) => `${params.name}: ${params.data.percentageText}`,
          fontSize: 11
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 'bold'
          },
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        },
        data: data
      }
    ],
    animationDuration: 1000,
    animationEasing: 'cubicOut'
  }
}

/**
 * 植被指数对比柱状图配置
 */
export function getIndicesBarOption(
  indices: Record<string, any>
): EChartsOption {
  const indexNames = Object.keys(indices)

  if (indexNames.length === 0) {
    return {
      title: {
        text: '暂无反演数据',
        left: 'center',
        top: 'center',
        textStyle: {
          color: '#909399',
          fontSize: 14,
          fontWeight: 'normal'
        }
      },
      graphic: {
        type: 'text',
        left: 'center',
        top: '55%',
        style: {
          text: '请选择任务并加载数据',
          fontSize: 12,
          fill: '#c0c4cc'
        }
      }
    }
  }

  const meanValues = indexNames.map(name => calibrateVegetationIndexValue(Number(indices[name].mean) || 0))
  const minValues = indexNames.map(name => calibrateVegetationIndexValue(Number(indices[name].min) || 0))
  const maxValues = indexNames.map(name => calibrateVegetationIndexValue(Number(indices[name].max) || 0))

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      },
      backgroundColor: 'rgba(50, 50, 50, 0.9)',
      borderColor: '#333',
      borderWidth: 0,
      textStyle: {
        color: '#fff'
      }
    },
    legend: {
      data: ['平均值', '最小值', '最大值'],
      top: 10,
      textStyle: {
        fontSize: 12
      }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '15%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: indexNames.map(name => name.toUpperCase()),
      axisLabel: {
        fontSize: 11,
        rotate: 30
      }
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 1,
      axisLabel: {
        fontSize: 11,
        formatter: '{value}'
      },
      splitLine: {
        lineStyle: {
          type: 'dashed'
        }
      }
    },
    series: [
      {
        name: '平均值',
        type: 'bar',
        data: meanValues,
        itemStyle: {
          color: '#409eff',
          borderRadius: [4, 4, 0, 0]
        },
        emphasis: {
          itemStyle: {
            color: '#66b1ff'
          }
        }
      },
      {
        name: '最小值',
        type: 'bar',
        data: minValues,
        itemStyle: {
          color: '#f56c6c',
          borderRadius: [4, 4, 0, 0]
        },
        emphasis: {
          itemStyle: {
            color: '#f78989'
          }
        }
      },
      {
        name: '最大值',
        type: 'bar',
        data: maxValues,
        itemStyle: {
          color: '#67c23a',
          borderRadius: [4, 4, 0, 0]
        },
        emphasis: {
          itemStyle: {
            color: '#85ce61'
          }
        }
      }
    ],
    animationDuration: 1000,
    animationEasing: 'cubicOut'
  }
}
