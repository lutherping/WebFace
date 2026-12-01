<template>
  <el-dialog 
    v-model="visible" 
    title="摄像头预览" 
    width="900px"
    @close="handleClose"
  >
    <div class="preview-container">
      <div class="video-section">
        <div class="video-wrapper">
          <!-- 实时图像显示 -->
          <div class="image-container">
            <img
              v-if="currentFrame"
              :src="currentFrame"
              :alt="cameraData?.name"
              class="preview-image"
            />
            <div v-else class="no-preview">
              <el-icon class="loading-icon"><Loading /></el-icon>
              <p>{{ isConnected ? '等待图像...' : '正在连接摄像头...' }}</p>
            </div>
          </div>

          <div v-if="!isConnected" class="connection-overlay">
            <el-icon class="loading-icon"><Loading /></el-icon>
            <p>正在连接摄像头...</p>
          </div>
        </div>
        
        <div class="video-controls">
          <el-button-group>
            <el-button :type="isPlaying ? 'danger' : 'success'" @click="togglePlay">
              <el-icon><component :is="isPlaying ? 'VideoPause' : 'VideoPlay'" /></el-icon>
              {{ isPlaying ? '暂停' : '播放' }}
            </el-button>
            <el-button @click="takeSnapshot">
              <el-icon><Camera /></el-icon>
              截图
            </el-button>
            <el-button @click="toggleFullscreen">
              <el-icon><FullScreen /></el-icon>
              全屏
            </el-button>
          </el-button-group>
        </div>
      </div>
      
      <div class="info-section">
        <el-descriptions title="摄像头信息" :column="1" border>
          <el-descriptions-item label="名称">
            {{ cameraData?.name || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="位置">
            {{ cameraData?.location || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="类型">
            <el-tag :type="getCameraTypeColor(cameraData?.camera_type)">
              {{ getCameraTypeText(cameraData?.camera_type) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="分辨率">
            {{ cameraData?.resolution || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusColor(cameraData?.status)">
              {{ getStatusText(cameraData?.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="连接地址">
            {{ cameraData?.url || '-' }}
          </el-descriptions-item>
        </el-descriptions>
        
        <div class="statistics" v-if="statistics">
          <h4>实时统计</h4>
          <el-row :gutter="20">
            <el-col :span="12">
              <div class="stat-item">
                <span class="stat-label">帧率:</span>
                <span class="stat-value">{{ statistics.fps || 0 }} FPS</span>
              </div>
            </el-col>
            <el-col :span="12">
              <div class="stat-item">
                <span class="stat-label">码率:</span>
                <span class="stat-value">{{ statistics.bitrate || 0 }} kbps</span>
              </div>
            </el-col>
          </el-row>
        </div>
      </div>
    </div>

    <template #footer>
      <el-button @click="handleClose">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading, VideoPlay, VideoPause, Camera, FullScreen } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  cameraData: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:modelValue'])

const visible = ref(false)
const videoRef = ref(null)
const isPlaying = ref(false)
const isConnected = ref(false)
const currentFrame = ref('')
const refreshInterval = ref(null)
const errorCount = ref(0) // 错误计数器
const refreshRate = ref(2000) // 动态刷新频率

const statistics = reactive({
  fps: 0,
  bitrate: 0
})

const cameraTypeMap = {
  ip_camera: { text: '网络摄像头', color: 'primary' },
  usb_camera: { text: 'USB摄像头', color: 'success' },
  rtsp_stream: { text: 'RTSP流', color: 'warning' }
}

const statusMap = {
  online: { text: '在线', color: 'success' },
  offline: { text: '离线', color: 'danger' },
  error: { text: '故障', color: 'warning' }
}

const getCameraTypeText = (type) => cameraTypeMap[type]?.text || '未知'
const getCameraTypeColor = (type) => cameraTypeMap[type]?.color || 'info'
const getStatusText = (status) => statusMap[status]?.text || '未知'
const getStatusColor = (status) => statusMap[status]?.color || 'info'

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    initializePreview()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
  if (!val) {
    cleanup()
  }
})

const initializePreview = async () => {
  console.log('初始化预览，摄像头数据:', props.cameraData)

  if (!props.cameraData?.id) {
    ElMessage.warning('摄像头信息不完整')
    return
  }

  // 重置状态
  currentFrame.value = ''
  isConnected.value = false
  isPlaying.value = false
  errorCount.value = 0
  refreshRate.value = 2000

  try {
    console.log(`正在获取摄像头 ${props.cameraData.id} 的帧...`)

    // 首先获取一帧图像
    const response = await fetch(`/api/v1/cameras/cameras/${props.cameraData.id}/frame/`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json'
      }
    })

    console.log('API响应状态:', response.status)

    if (response.ok) {
      const data = await response.json()
      console.log('API响应数据:', { success: data.success, mode: data.mode, hasImage: !!data.image })

      if (data.success) {
        currentFrame.value = data.image
        isConnected.value = true
        isPlaying.value = true

        console.log('图像设置成功，开始定期刷新')

        // 显示成功信息
        let successMessage = '预览已启动'
        if (data.note) {
          successMessage += ': ' + data.note
        }

        // 开始定期刷新
        startRefreshInterval()
        ElMessage.success(successMessage)
      } else {
        // API返回失败，显示具体错误信息
        const errorType = data.error_type || 'unknown'
        let errorMessage = data.error || '获取图像失败'

        // 根据错误类型提供更具体的错误信息
        if (errorType === 'camera_disabled') {
          errorMessage = '摄像头未启用，请先启用摄像头后再获取画面'
        } else if (props.cameraData?.device_type === 'local') {
          if (errorType === 'device_error') {
            errorMessage = '本地摄像头设备不可用，请检查摄像头是否正确连接'
          } else if (errorType === 'permission_error') {
            errorMessage = '无法访问摄像头，请检查应用是否有摄像头访问权限'
          } else if (errorType === 'occupied_error') {
            errorMessage = '摄像头被其他应用占用，请关闭其他使用摄像头的应用'
          } else {
            errorMessage = `本地摄像头错误: ${errorMessage}`
          }
        } else if (props.cameraData?.device_type === 'network') {
          if (errorType === 'network_error') {
            errorMessage = '网络连接失败，请检查摄像头IP地址和网络连接'
          } else if (errorType === 'stream_error') {
            errorMessage = '无法获取视频流，请检查RTSP地址和认证信息'
          } else if (errorType === 'connection_error') {
            errorMessage = '连接摄像头失败，设备可能离线或网络不稳定'
          }
        }

        throw new Error(errorMessage)
      }
    } else {
      // 处理HTTP错误
      let errorMessage = `HTTP ${response.status}: 请求失败`
      try {
        const errorData = await response.json()
        if (errorData.error) {
          const errorType = errorData.error_type || 'unknown'
          if (errorType === 'camera_disabled') {
            errorMessage = '摄像头未启用，请先启用摄像头后再获取画面'
          } else if (errorType === 'network_error') {
            errorMessage = '网络连接失败，请检查摄像头配置'
          } else if (errorType === 'stream_error') {
            errorMessage = '无法获取视频流，请检查摄像头设置'
          } else {
            errorMessage = errorData.error
          }
        }
      } catch (e) {
        // JSON解析失败，使用默认错误消息
      }
      throw new Error(errorMessage)
    }
  } catch (error) {
    console.error('预览初始化失败:', error)
    ElMessage.error(`预览初始化失败: ${error.message}`)
    isConnected.value = false
  }
}

// 开始刷新间隔
const startRefreshInterval = () => {
  if (refreshInterval.value) {
    clearInterval(refreshInterval.value)
  }

  refreshInterval.value = setInterval(async () => {
    if (!isPlaying.value || !props.cameraData?.id) {
      return
    }

    try {
      const response = await fetch(`/api/v1/cameras/cameras/${props.cameraData.id}/frame/`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json'
        },
        signal: AbortSignal.timeout(8000) // 8秒超时，给后端更多处理时间
      })

      if (response.ok) {
        const data = await response.json()
        if (data.success) {
          currentFrame.value = data.image

          // 成功时重置错误计数和刷新频率
          errorCount.value = 0
          if (refreshRate.value > 4000) { // 提高基础刷新频率到4秒
            refreshRate.value = 4000
            console.log('连接恢复，重置刷新频率到4秒')
            // 重启定时器以应用新的频率
            stopRefreshInterval()
            startRefreshInterval()
          }
        } else {
          // API返回失败，增加错误计数
          console.error('预览刷新失败:', data.error)
          errorCount.value++

          // 连续错误时降低刷新频率，但不停止预览
          if (errorCount.value >= 3) {
            const oldRate = refreshRate.value
            refreshRate.value = Math.min(refreshRate.value * 1.5, 15000) // 最大15秒
            if (refreshRate.value !== oldRate) {
              console.log(`连续错误${errorCount.value}次，降低刷新频率到${refreshRate.value}ms`)
              // 重启定时器以应用新的频率
              stopRefreshInterval()
              startRefreshInterval()
            }
          }

          // 根据错误类型显示不同的消息（但不停止预览）
          if (data.error_type === 'camera_disabled') {
            ElMessage.warning('摄像头已被停用')
            stopPreview() // 只有在摄像头被停用时才停止预览
          } else if (errorCount.value === 1) {
            // 只在第一次错误时显示消息，避免频繁弹窗
            ElMessage.error(`预览错误: ${data.error}`)
          }
        }
      } else {
        // HTTP错误，增加错误计数并降低频率
        console.error('预览刷新HTTP错误:', response.status)
        errorCount.value++

        if (errorCount.value >= 5) {
          // 连续5次HTTP错误才停止预览
          stopPreview()
          ElMessage.error('预览中断: 网络连接持续失败')
        } else {
          // 降低刷新频率但继续尝试
          const oldRate = refreshRate.value
          refreshRate.value = Math.min(refreshRate.value * 2, 20000) // 最大20秒
          if (refreshRate.value !== oldRate && errorCount.value === 1) {
            ElMessage.warning('网络连接不稳定，降低刷新频率')
          }
        }
      }
    } catch (error) {
      console.error('刷新帧失败:', error)
      
      // 区分超时错误和网络错误
      if (error.name === 'AbortError') {
        console.log('请求超时，跳过此次更新')
        return // 超时不增加错误计数，直接跳过
      }
      
      errorCount.value++

      if (errorCount.value >= 5) {
        // 连续5次网络错误才停止预览
        stopPreview()
        ElMessage.error('预览中断: 网络错误')
      } else if (errorCount.value === 1) {
        ElMessage.warning('网络连接不稳定')
      }
    }
  }, refreshRate.value) // 使用动态刷新频率
}

// 停止刷新间隔
const stopRefreshInterval = () => {
  if (refreshInterval.value) {
    clearInterval(refreshInterval.value)
    refreshInterval.value = null
  }
}

const togglePlay = () => {
  if (isPlaying.value) {
    // 暂停
    isPlaying.value = false
    stopRefreshInterval()
    ElMessage.success('预览已暂停')
  } else {
    // 播放
    isPlaying.value = true
    startRefreshInterval()
    ElMessage.success('预览已恢复')
  }
}

const takeSnapshot = () => {
  if (currentFrame.value) {
    // 创建下载链接
    const link = document.createElement('a')
    link.href = currentFrame.value
    link.download = `${props.cameraData?.name || 'camera'}_${new Date().getTime()}.jpg`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    ElMessage.success('截图已保存')
  } else {
    ElMessage.warning('当前没有可用的图像')
  }
}

const toggleFullscreen = () => {
  const imageContainer = document.querySelector('.image-container')
  if (!imageContainer) return

  if (imageContainer.requestFullscreen) {
    imageContainer.requestFullscreen()
  }
}

const cleanup = () => {
  stopRefreshInterval()
  isPlaying.value = false
  isConnected.value = false
  currentFrame.value = ''
  errorCount.value = 0
  refreshRate.value = 2000
}

const handleClose = () => {
  visible.value = false
}

onUnmounted(() => {
  cleanup()
})
</script>

<style scoped>
.preview-container {
  display: flex;
  gap: 20px;
}

.video-section {
  flex: 2;
}

.video-wrapper {
  position: relative;
  background: #000;
  border-radius: 8px;
  overflow: hidden;
}

.image-container {
  width: 100%;
  height: 300px;
  background: #000;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  border-radius: 8px;
  overflow: hidden;
}

.preview-image {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.no-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 14px;
}

.connection-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.7);
  color: white;
}

.loading-icon {
  font-size: 24px;
  margin-bottom: 10px;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.video-controls {
  margin-top: 10px;
  text-align: center;
}

.info-section {
  flex: 1;
}

.statistics {
  margin-top: 20px;
}

.stat-item {
  display: flex;
  justify-content: space-between;
  margin: 5px 0;
}

.stat-label {
  color: #666;
}

.stat-value {
  font-weight: bold;
}
</style> 