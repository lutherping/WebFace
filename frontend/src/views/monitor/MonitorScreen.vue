<template>
  <div class="monitor-screen">
    <!-- 专业监控顶部控制栏 -->
    <div class="monitor-header">
      <div class="header-left">
        <div class="logo-section">
          <div class="system-badge">
            <el-icon class="logo-icon"><Monitor /></el-icon>
            <div class="system-info">
              <h1>监狱智能监控系统</h1>
              <span class="system-subtitle">NEIJIANG PRISON INTELLIGENT MONITORING SYSTEM</span>
            </div>
          </div>
        </div>
        <div class="status-indicators">
          <div class="indicator-group">
            <div class="prison-status prison-status--online">
              <div class="prison-status__dot"></div>
              <span class="status-label">在线设备</span>
              <span class="status-count">{{ onlineCameras.length }}</span>
            </div>
            <div class="prison-status prison-status--offline">
              <div class="prison-status__dot"></div>
              <span class="status-label">离线设备</span>
              <span class="status-count">{{ cameraList.length - onlineCameras.length }}</span>
            </div>
            <div class="prison-status prison-status--maintenance">
              <div class="prison-status__dot"></div>
              <span class="status-label">总设备数</span>
              <span class="status-count">{{ cameraList.length }}</span>
            </div>
          </div>
          <div class="time-display">
            <div class="time-label">系统时间</div>
            <div class="time-value">{{ currentTime }}</div>
          </div>
        </div>
      </div>
      <div class="header-right">
        <div class="control-panel">
          <div class="control-item">
            <label>布局模式</label>
            <el-select
              v-model="selectedLayout"
              size="default"
              class="layout-selector"
              @change="handleLayoutChange"
            >
              <el-option label="1×1" value="1x1" />
              <el-option label="2×2" value="2x2" />
              <el-option label="3×3" value="3x3" />
              <el-option label="4×4" value="4x4" />
            </el-select>
          </div>

          <div class="control-buttons">
            <button class="prison-btn prison-btn--ghost" @click="handleRefresh" :disabled="loading">
              <el-icon><Refresh /></el-icon>
              <span>刷新监控</span>
            </button>
            <button class="prison-btn prison-btn--ghost" @click="toggleFullscreen">
              <el-icon><FullScreen /></el-icon>
              <span>全屏显示</span>
            </button>
            <button class="prison-btn prison-btn--primary" @click="toggleSidebar">
              <el-icon><Setting /></el-icon>
              <span>设备管理</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 主监控区域 -->
    <div class="monitor-main" :class="{ 'sidebar-open': !sidebarCollapsed }">
      <!-- 摄像头网格 -->
      <div class="monitor-grid" :class="`layout-${selectedLayout}`">
        <div
          v-for="(camera, index) in displayCameras"
          :key="camera?.id || `empty-${index}`"
          class="camera-cell"
          :class="{
            'empty': !camera,
            'selected': selectedCamera?.id === camera?.id,
            'offline': camera && camera.status !== 'ONLINE'
          }"
          @click="handleCameraSelect(camera)"
        >
          <div v-if="camera" class="camera-content">
          <!-- 摄像头标题 -->
          <div class="camera-title">
            <span class="camera-name">{{ camera.name }}</span>
            <span class="camera-status" :class="camera.status ? camera.status.toUpperCase() : 'OFFLINE'">
              <el-icon>
                <component :is="getStatusIcon(camera.status)" />
              </el-icon>
            </span>
          </div>

          <!-- 视频区域 -->
          <div class="video-container">
            <video
              v-if="camera.status && camera.status.toUpperCase() === 'ONLINE' && camera.device_type === 'local'"
              :ref="el => setVideoRef(camera.id, el)"
              class="camera-video"
              autoplay
              muted
              playsinline
              @loadedmetadata="handleVideoLoaded(camera)"
              @error="handleVideoError(camera)"
            >
              您的浏览器不支持视频播放
            </video>

            <!-- 网络摄像头视频流 -->
            <div v-else-if="camera.status && camera.status.toUpperCase() === 'ONLINE' && camera.device_type === 'network'" class="network-camera-container">
              <img
                :ref="el => setImageRef(camera.id, el)"
                class="camera-image"
                :src="getNetworkCameraImage(camera.id)"
                @click="handleNetworkCameraClick(camera)"
                @error="handleImageError(camera.id)"
                alt="网络摄像头"
              />

              <!-- 连接状态指示器 -->
              <div class="stream-status" :class="getStreamStatus(camera.id)">
                <el-icon v-if="getStreamStatus(camera.id) === 'connecting'"><Loading /></el-icon>
                <el-icon v-else-if="getStreamStatus(camera.id) === 'connected'"><VideoCamera /></el-icon>
                <el-icon v-else><Warning /></el-icon>
                <span>{{ getStreamStatusText(camera.id) }}</span>
              </div>

              <!-- 控制按钮 -->
              <div class="stream-controls">
                <el-button
                  size="small"
                  type="primary"
                  @click="toggleNetworkStream(camera)"
                  :loading="streamStates[camera.id]?.connecting"
                >
                  {{ streamStates[camera.id]?.connected ? '停止' : '播放' }}
                </el-button>
                <el-button
                  size="small"
                  @click="refreshNetworkCamera(camera)"
                  :loading="streamStates[camera.id]?.refreshing"
                >
                  刷新
                </el-button>
              </div>
            </div>

            <!-- 离线状态 -->
            <div v-else class="offline-placeholder">
              <el-icon class="offline-icon"><VideoPause /></el-icon>
              <p>摄像头离线</p>
              <p class="offline-detail">{{ camera.device_type_display }}</p>
            </div>
          </div>

          <!-- 摄像头信息 -->
          <div class="camera-info">
            <span class="device-type">{{ camera.device_type_display }}</span>
            <span class="monitor-area">{{ getMonitorAreaName(camera.monitor_area) }}</span>
          </div>
        </div>

          <div v-else class="empty-cell">
            <el-icon class="empty-icon"><Plus /></el-icon>
            <p>空位</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 专业设备管理侧边栏 -->
    <div class="device-sidebar" :class="{ 'collapsed': sidebarCollapsed }">
      <div class="sidebar-header">
        <div class="sidebar-title">
          <div class="title-icon">
            <el-icon><VideoCamera /></el-icon>
          </div>
          <div class="title-text">
            <h3>设备管理中心</h3>
            <span class="title-subtitle">DEVICE MANAGEMENT CENTER</span>
          </div>
        </div>
        <el-button
          text
          @click="toggleSidebar"
          class="collapse-btn"
        >
          <el-icon>
            <component :is="sidebarCollapsed ? 'ArrowLeft' : 'ArrowRight'" />
          </el-icon>
        </el-button>
      </div>

      <div class="sidebar-content" v-show="!sidebarCollapsed">
        <div class="camera-filter">
          <el-input
            v-model="filterText"
            placeholder="搜索设备名称或区域"
            clearable
            size="default"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>

        <div class="camera-stats">
          <div class="stat-item">
            <span class="stat-label">总设备</span>
            <span class="stat-value">{{ paginatedCameras.total }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">在线</span>
            <span class="stat-value online">{{ onlineCameras.length }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">离线</span>
            <span class="stat-value offline">{{ paginatedCameras.total - onlineCameras.length }}</span>
          </div>
        </div>

        <div class="camera-list">
          <div
            v-for="camera in paginatedCameras.data"
            :key="camera.id"
            class="camera-item"
            :class="{
              'active': selectedCamera?.id === camera.id,
              'offline': !camera.status || camera.status.toUpperCase() !== 'ONLINE'
            }"
            @click="handleCameraSelect(camera)"
          >
            <div class="camera-item-content">
              <div class="camera-avatar">
                <el-icon>
                  <component :is="camera.device_type === 'local' ? 'VideoCamera' : 'Monitor'" />
                </el-icon>
              </div>
              <div class="camera-item-info">
                <div class="camera-item-name">{{ camera.name }}</div>
                <div class="camera-item-details">
                  <span class="device-type">{{ camera.device_type_display }}</span>
                  <span class="area-name">{{ getMonitorAreaName(camera.monitor_area) }}</span>
                </div>
              </div>
              <div class="camera-item-status" :class="camera.status ? camera.status.toUpperCase() : 'OFFLINE'">
                <el-icon>
                  <component :is="getStatusIcon(camera.status)" />
                </el-icon>
              </div>
            </div>
          </div>
        </div>

        <!-- 分页控件 -->
        <div class="pagination-wrapper" v-if="paginatedCameras.totalPages > 1">
          <el-pagination
            v-model:current-page="currentPage"
            :page-size="pageSize"
            :total="paginatedCameras.total"
            layout="prev, pager, next"
            small
            background
            @current-change="handlePageChange"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Refresh,
  FullScreen,
  Plus,
  Search,
  ArrowLeft,
  ArrowRight,
  VideoPause,
  SuccessFilled,
  Warning,
  CircleCloseFilled,
  VideoCamera,
  Monitor,
  Clock,
  Menu,
  Loading,
  Setting
} from '@element-plus/icons-vue'

// 响应式数据
const loading = ref(false)
const selectedLayout = ref('2x2')
const selectedCamera = ref(null)
const sidebarCollapsed = ref(false)
const filterText = ref('')
const currentTime = ref('')
const cameraList = ref([])
const monitorAreas = ref([])
const videoRefs = ref(new Map())
const imageRefs = ref(new Map())
const streamStates = ref({})
const networkCameraImages = ref({})
const refreshIntervals = ref(new Map())
const currentPage = ref(1)
const pageSize = ref(8)
const websocketConnections = ref(new Map())

// 计算属性
const onlineCameras = computed(() =>
  cameraList.value.filter(camera => camera.status && camera.status.toUpperCase() === 'ONLINE')
)

const filteredCameras = computed(() => {
  if (!filterText.value) return cameraList.value
  return cameraList.value.filter(camera =>
    camera.name.toLowerCase().includes(filterText.value.toLowerCase()) ||
    getMonitorAreaName(camera.monitor_area).toLowerCase().includes(filterText.value.toLowerCase())
  )
})

const paginatedCameras = computed(() => {
  const filtered = filteredCameras.value
  const total = filtered.length
  const totalPages = Math.ceil(total / pageSize.value)
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  const data = filtered.slice(start, end)

  return {
    data,
    total,
    totalPages,
    currentPage: currentPage.value,
    pageSize: pageSize.value
  }
})

const displayCameras = computed(() => {
  const layouts = {
    '1x1': 1,
    '2x2': 4,
    '3x3': 9,
    '4x4': 16
  }

  const maxCells = layouts[selectedLayout.value] || 4
  // 显示所有摄像头，不只是在线的
  const cameras = [...cameraList.value]

  // 填充空位
  while (cameras.length < maxCells) {
    cameras.push(null)
  }

  return cameras.slice(0, maxCells)
})

// 方法
const setVideoRef = (cameraId, el) => {
  if (el) {
    videoRefs.value.set(cameraId, el)
  }
}

const setImageRef = (cameraId, el) => {
  if (el) {
    imageRefs.value.set(cameraId, el)
  }
}

const getStatusIcon = (status) => {
  const normalizedStatus = status ? status.toUpperCase() : 'OFFLINE'
  const icons = {
    'ONLINE': SuccessFilled,
    'OFFLINE': CircleCloseFilled,
    'ERROR': Warning
  }
  return icons[normalizedStatus] || Warning
}

const handleLayoutChange = () => {
  // 布局改变时重新初始化视频流
  setTimeout(() => {
    initializeVideoStreams()
  }, 100)
}

const toggleSidebar = () => {
  sidebarCollapsed.value = !sidebarCollapsed.value
}

const handleCameraSelect = (camera) => {
  if (!camera) return
  selectedCamera.value = camera
}

const handlePageChange = (page) => {
  currentPage.value = page
}

// 网络摄像头流状态管理
const getStreamStatus = (cameraId) => {
  const state = streamStates.value[cameraId]
  if (!state) return 'disconnected'
  if (state.connecting) return 'connecting'
  if (state.connected) return 'connected'
  return 'disconnected'
}

const getStreamStatusText = (cameraId) => {
  const status = getStreamStatus(cameraId)
  const texts = {
    'connecting': '连接中...',
    'connected': '已连接',
    'disconnected': '未连接'
  }
  return texts[status] || '未知状态'
}

// 获取网络摄像头图像
const getNetworkCameraImage = (cameraId) => {
  return networkCameraImages.value[cameraId] || ''
}

// 切换网络摄像头流
const toggleNetworkStream = async (camera) => {
  const isConnected = streamStates.value[camera.id]?.connected

  if (isConnected) {
    await stopNetworkStream(camera.id)
  } else {
    await startNetworkStream(camera)
  }
}

// 启动网络摄像头流 - WebSocket方案
const startNetworkStream = async (camera) => {
  try {
    // 初始化状态
    streamStates.value[camera.id] = {
      connecting: true,
      connected: false,
      error: null
    }

    // 建立WebSocket连接 - 使用正确的端口8001
    const wsUrl = `ws://localhost:8001/ws/camera/${camera.id}/stream/`
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      console.log(`🔌 WebSocket连接成功: ${camera.name}`)
      streamStates.value[camera.id] = {
        connecting: false,
        connected: true,
        error: null
      }
      ElMessage.success(`${camera.name}: WebSocket连接成功`)

      // 发送启动流命令
      ws.send(JSON.stringify({
        action: 'start_stream'
      }))
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'frame' && data.data) {
          // 更新图像
          networkCameraImages.value[camera.id] = `data:image/jpeg;base64,${data.data}`
        }
      } catch (error) {
        console.error('WebSocket消息解析失败:', error)
      }
    }

    ws.onerror = (error) => {
      console.error(`❌ WebSocket错误: ${camera.name}`, error)
      streamStates.value[camera.id] = {
        connecting: false,
        connected: false,
        error: 'WebSocket连接失败'
      }
      ElMessage.error(`${camera.name}: WebSocket连接失败`)
    }

    ws.onclose = () => {
      console.log(`🔌 WebSocket连接关闭: ${camera.name}`)
      streamStates.value[camera.id] = {
        connecting: false,
        connected: false,
        error: null
      }

      // 清理连接
      if (websocketConnections.value.has(camera.id)) {
        websocketConnections.value.delete(camera.id)
      }
    }

    // 保存WebSocket连接
    websocketConnections.value.set(camera.id, ws)

  } catch (error) {
    console.error(`❌ 启动监控大屏流失败: ${camera.name}`, error)
    streamStates.value[camera.id] = {
      connecting: false,
      connected: false,
      error: '连接失败'
    }
    ElMessage.error(`${camera.name}: 连接失败`)
  }
}



// 停止网络摄像头流 - WebSocket方案
const stopNetworkStream = async (cameraId) => {
  // 关闭WebSocket连接
  const ws = websocketConnections.value.get(cameraId)
  if (ws) {
    ws.close()
    websocketConnections.value.delete(cameraId)
  }

  // 清除定时器
  const interval = refreshIntervals.value.get(cameraId)
  if (interval) {
    clearInterval(interval)
    refreshIntervals.value.delete(cameraId)
  }

  // 清除图像
  networkCameraImages.value[cameraId] = ''

  // 更新状态
  streamStates.value[cameraId] = {
    connecting: false,
    connected: false,
    error: null
  }
}

// 刷新网络摄像头
const refreshNetworkCamera = async (camera) => {
  if (!streamStates.value[camera.id]) {
    streamStates.value[camera.id] = {}
  }

  streamStates.value[camera.id].refreshing = true

  try {
    const response = await fetch(`/api/v1/cameras/cameras/${camera.id}/frame/`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include',
    })

    if (response.ok) {
      const data = await response.json()
      if (data.success) {
        networkCameraImages.value[camera.id] = data.image
        ElMessage.success('刷新成功')
      } else {
        throw new Error(data.error || '获取图像失败')
      }
    } else {
      throw new Error('网络请求失败')
    }
  } catch (error) {
    console.error(`刷新摄像头失败: ${camera.name}`, error)
    ElMessage.error(`刷新失败: ${error.message}`)
  } finally {
    streamStates.value[camera.id].refreshing = false
  }
}

// 处理图像加载错误
const handleImageError = (cameraId) => {
  console.error(`摄像头 ${cameraId} 图像加载失败`)
  networkCameraImages.value[cameraId] = ''
}

// 处理网络摄像头点击
const handleNetworkCameraClick = (camera) => {
  selectedCamera.value = camera
}

const handleRefresh = async () => {
  loading.value = true
  try {
    await loadMonitorAreas()
    await loadCameraList()
    await initializeVideoStreams()
    ElMessage.success('刷新成功')
  } catch (error) {
    ElMessage.error('刷新失败')
  } finally {
    loading.value = false
  }
}

const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen()
  } else {
    document.exitFullscreen()
  }
}

const updateTime = () => {
  currentTime.value = new Date().toLocaleString()
}

// 加载监控区域列表
const loadMonitorAreas = async () => {
  try {
    const response = await fetch('/api/v1/cameras/monitor-areas/', {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include',
    })

    if (response.ok) {
      const data = await response.json()
      monitorAreas.value = data || []
    }
  } catch (error) {
    console.error('加载监控区域失败:', error)
  }
}

// 获取监控区域名称
const getMonitorAreaName = (areaId) => {
  const area = monitorAreas.value.find(a => a.id === areaId)
  return area ? area.name : '未分配'
}

// 加载摄像头列表
const loadCameraList = async () => {
  try {
    const response = await fetch('/api/v1/cameras/cameras/', {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include',
    })

    if (response.ok) {
      const data = await response.json()
      cameraList.value = data.results || data || []
    } else {
      throw new Error('加载摄像头列表失败')
    }
  } catch (error) {
    console.error('加载摄像头列表失败:', error)
    ElMessage.error('加载摄像头列表失败')
  }
}

// 初始化视频流
const initializeVideoStreams = async () => {
  for (const camera of displayCameras.value) {
    if (!camera || !camera.status || camera.status.toUpperCase() !== 'ONLINE') continue

    try {
      if (camera.device_type === 'local') {
        // 本地摄像头使用getUserMedia
        const videoEl = videoRefs.value.get(camera.id)
        if (videoEl) {
          await startCameraStream(camera, videoEl)
        }
      } else if (camera.device_type === 'network') {
        // 网络摄像头自动启动WebSocket流
        await startNetworkStream(camera)
      }
    } catch (error) {
      console.error(`摄像头 ${camera.name} 流初始化失败:`, error)
    }
  }
}

// 启动摄像头流
const startCameraStream = async (camera, videoElement) => {
  try {
    if (camera.device_type === 'local') {
      // 本地摄像头使用 getUserMedia
      await startLocalCameraStream(camera, videoElement)
    } else if (camera.device_type === 'network') {
      // 网络摄像头使用 RTSP 流
      await startNetworkCameraStream(camera, videoElement)
    }
  } catch (error) {
    console.error(`启动摄像头流失败:`, error)
    throw error
  }
}

// 启动本地摄像头流
const startLocalCameraStream = async (camera, videoElement) => {
  try {
    // 获取所有视频设备
    const devices = await navigator.mediaDevices.enumerateDevices()
    const videoDevices = devices.filter(device => device.kind === 'videoinput')
    
    if (videoDevices.length === 0) {
      throw new Error('未找到本地摄像头设备')
    }
    
    // 根据设备索引选择摄像头
    const deviceIndex = camera.local_device_index || 0
    const targetDevice = videoDevices[deviceIndex]
    
    if (!targetDevice) {
      throw new Error(`未找到索引为 ${deviceIndex} 的摄像头设备`)
    }
    
    const constraints = {
      video: {
        deviceId: { exact: targetDevice.deviceId },
        width: { ideal: 640 },
        height: { ideal: 480 }
      }
    }
    
    const stream = await navigator.mediaDevices.getUserMedia(constraints)
    videoElement.srcObject = stream
    
    console.log(`本地摄像头 ${camera.name} 流启动成功`)
  } catch (error) {
    console.error(`本地摄像头 ${camera.name} 流启动失败:`, error)
    throw error
  }
}

// 启动网络摄像头流
const startNetworkCameraStream = async (camera, videoElement) => {
  try {
    if (!camera.rtsp_url) {
      throw new Error('RTSP地址未配置')
    }

    // 网络摄像头现在通过模板直接显示占位符，不需要特殊处理
    console.log(`网络摄像头 ${camera.name} 使用模板占位符显示`)
  } catch (error) {
    console.error(`网络摄像头 ${camera.name} 处理失败:`, error)
    throw error
  }
}

const handleVideoLoaded = (camera) => {
  console.log(`摄像头 ${camera.name} 视频加载完成`)
}

const handleVideoError = (camera) => {
  console.error(`摄像头 ${camera.name} 视频加载失败`)
  ElMessage.error(`摄像头 ${camera.name} 连接失败`)
}

// 生命周期
onMounted(async () => {
  updateTime()
  const timeInterval = setInterval(updateTime, 1000)

  await loadMonitorAreas()
  await loadCameraList()
  await initializeVideoStreams()

  onUnmounted(() => {
    clearInterval(timeInterval)
    // 停止所有视频流
    videoRefs.value.forEach(video => {
      if (video.srcObject) {
        video.srcObject.getTracks().forEach(track => track.stop())
      }
    })
    // 清除所有网络摄像头定时器和WebSocket连接
    refreshIntervals.value.forEach(interval => {
      clearInterval(interval)
    })
    websocketConnections.value.forEach(ws => {
      ws.close()
    })
  })
})
</script>

<style scoped>
.monitor-screen {
  height: 100vh;
  background: var(--prison-primary);
  background-image:
    radial-gradient(circle at 20% 80%, rgba(30, 58, 138, 0.1) 0%, transparent 50%),
    radial-gradient(circle at 80% 20%, rgba(16, 185, 129, 0.05) 0%, transparent 50%);
  color: var(--text-primary);
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
  font-family: var(--font-family-base);
}

.monitor-header {
  height: 100px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 40px;
  background: linear-gradient(90deg,
    rgba(15, 23, 42, 0.95) 0%,
    rgba(30, 41, 59, 0.9) 50%,
    rgba(15, 23, 42, 0.95) 100%);
  backdrop-filter: blur(20px);
  border-bottom: 2px solid var(--prison-accent);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.6);
  z-index: 100;
  position: relative;
}

.monitor-header::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg,
    transparent 0%,
    var(--prison-accent) 50%,
    transparent 100%);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 40px;
  flex: 1;
}

.system-badge {
  display: flex;
  align-items: center;
  gap: 16px;
}

.logo-icon {
  font-size: 40px;
  color: var(--prison-accent);
  background: linear-gradient(45deg, var(--prison-accent), #d97706);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  filter: drop-shadow(0 0 12px rgba(245, 158, 11, 0.6));
  animation: logoGlow 3s ease-in-out infinite alternate;
}

@keyframes logoGlow {
  0% { filter: drop-shadow(0 0 12px rgba(245, 158, 11, 0.6)); }
  100% { filter: drop-shadow(0 0 20px rgba(245, 158, 11, 0.8)); }
}

.system-info h1 {
  margin: 0;
  font-size: 26px;
  font-weight: var(--font-weight-bold);
  color: var(--text-primary);
  letter-spacing: 1.2px;
  text-shadow: 0 2px 8px rgba(0, 0, 0, 0.7);
  font-family: var(--font-family-display);
}

.system-subtitle {
  font-size: 11px;
  color: var(--prison-accent);
  font-weight: var(--font-weight-medium);
  letter-spacing: 2.5px;
  text-transform: uppercase;
  opacity: 0.9;
}

.status-indicators {
  display: flex;
  align-items: center;
  gap: 32px;
}

.indicator-group {
  display: flex;
  gap: 24px;
}

/* 使用监狱主题的状态指示器样式 */
.prison-status {
  /* 样式已在 prison-theme.scss 中定义 */
}

.status-label {
  font-size: 12px;
  color: #8892b0;
  font-weight: 500;
}

.status-count {
  font-size: 16px;
  font-weight: 700;
  color: #ffffff;
  min-width: 24px;
  text-align: center;
}

.time-display {
  text-align: right;
  padding: 12px 20px;
  background: rgba(245, 158, 11, 0.1);
  border-radius: 12px;
  border: 1px solid rgba(245, 158, 11, 0.3);
  backdrop-filter: blur(10px);
  box-shadow: 0 4px 16px rgba(245, 158, 11, 0.1);
}

.time-label {
  font-size: 11px;
  color: var(--prison-accent);
  margin-bottom: 4px;
  font-weight: var(--font-weight-medium);
  text-transform: uppercase;
  letter-spacing: 1px;
}

.time-value {
  font-size: 16px;
  font-weight: var(--font-weight-bold);
  color: var(--text-primary);
  font-family: var(--font-family-mono);
  text-shadow: 0 1px 3px rgba(0, 0, 0, 0.5);
}

.header-right {
  display: flex;
  align-items: center;
}

.control-panel {
  display: flex;
  align-items: center;
  gap: 24px;
}

.control-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.control-item label {
  font-size: 11px;
  color: #8892b0;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.layout-selector {
  width: 120px;
}

.layout-selector :deep(.el-input__inner) {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #ffffff;
  font-weight: 600;
}

.control-buttons {
  display: flex;
  gap: 12px;
}

.control-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 16px;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #ffffff;
  font-weight: 500;
  transition: all 0.3s ease;
}

.control-btn:hover {
  background: rgba(0, 123, 255, 0.2);
  border-color: rgba(0, 123, 255, 0.5);
  transform: translateY(-1px);
}

.control-btn span {
  font-size: 12px;
}

/* 主监控区域自适应布局 */
.monitor-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  transition: margin-right 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

.monitor-main.sidebar-open {
  margin-right: 400px;
}

.monitor-grid {
  flex: 1;
  display: grid;
  gap: 16px;
  padding: 24px;
  background: transparent;
}

.layout-1x1 {
  grid-template-columns: 1fr;
  grid-template-rows: 1fr;
}

.layout-2x2 {
  grid-template-columns: 1fr 1fr;
  grid-template-rows: 1fr 1fr;
}

.layout-3x3 {
  grid-template-columns: repeat(3, 1fr);
  grid-template-rows: repeat(3, 1fr);
}

.layout-4x4 {
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, 1fr);
}

.camera-cell {
  background: rgba(255, 255, 255, 0.05);
  border: 2px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  backdrop-filter: blur(10px);
}

.camera-cell:hover {
  border-color: #409eff;
  box-shadow: 0 8px 32px rgba(64, 158, 255, 0.2);
  transform: translateY(-2px);
}

.camera-cell.selected {
  border-color: #67c23a;
  box-shadow: 0 8px 32px rgba(103, 194, 58, 0.3);
  background: rgba(103, 194, 58, 0.1);
}

.camera-cell.offline {
  border-color: #f56c6c;
  background: rgba(245, 108, 108, 0.05);
}

.camera-cell.empty {
  border-style: dashed;
  border-color: rgba(255, 255, 255, 0.2);
  background: rgba(255, 255, 255, 0.02);
}

.camera-content {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.camera-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: blur(10px);
  font-size: 14px;
  font-weight: 600;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.camera-name {
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.camera-status {
  display: flex;
  align-items: center;
  font-size: 16px;
}

.camera-status.ONLINE {
  color: #67c23a;
  filter: drop-shadow(0 0 4px rgba(103, 194, 58, 0.5));
}

.camera-status.OFFLINE {
  color: #f56c6c;
  filter: drop-shadow(0 0 4px rgba(245, 108, 108, 0.5));
}

.camera-status.ERROR {
  color: #e6a23c;
  filter: drop-shadow(0 0 4px rgba(230, 162, 60, 0.5));
}

.video-container {
  flex: 1;
  position: relative;
  background: #000;
}

.camera-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.camera-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  cursor: pointer;
  background: #000;
}

.network-camera-container {
  position: relative;
  height: 100%;
  background: #000;
}

.stream-status {
  position: absolute;
  top: 12px;
  left: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: blur(10px);
  border-radius: 20px;
  font-size: 12px;
  color: #fff;
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.stream-status.connecting {
  color: #e6a23c;
  border-color: rgba(230, 162, 60, 0.3);
}

.stream-status.connected {
  color: #67c23a;
  border-color: rgba(103, 194, 58, 0.3);
}

.stream-status.disconnected {
  color: #f56c6c;
  border-color: rgba(245, 108, 108, 0.3);
}

.stream-controls {
  position: absolute;
  bottom: 12px;
  right: 12px;
  display: flex;
  gap: 8px;
}

.offline-placeholder {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #f56c6c;
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.1) 0%, rgba(245, 108, 108, 0.05) 100%);
  backdrop-filter: blur(10px);
}

.offline-icon {
  font-size: 64px;
  margin-bottom: 16px;
  filter: drop-shadow(0 0 8px rgba(245, 108, 108, 0.3));
}

.offline-placeholder p {
  font-size: 16px;
  font-weight: 500;
  margin: 0 0 8px 0;
  color: #fff;
}

.offline-detail {
  font-size: 12px;
  color: #f56c6c;
  margin: 0;
  opacity: 0.8;
}

.network-camera-placeholder {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, rgba(230, 162, 60, 0.1) 0%, rgba(230, 162, 60, 0.05) 100%);
  backdrop-filter: blur(10px);
}

.network-camera-content {
  text-align: center;
  color: #e6a23c;
  padding: 20px;
}

.network-icon {
  font-size: 64px;
  margin-bottom: 20px;
  color: #e6a23c;
  filter: drop-shadow(0 0 8px rgba(230, 162, 60, 0.3));
}

.network-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 12px 0;
  color: #fff;
}

.network-subtitle {
  font-size: 14px;
  margin: 0 0 20px 0;
  color: #e6a23c;
  opacity: 0.9;
}

.rtsp-info {
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(10px);
  padding: 12px 16px;
  border-radius: 8px;
  font-size: 12px;
  max-width: 320px;
  word-break: break-all;
  border: 1px solid rgba(230, 162, 60, 0.2);
}

.rtsp-label {
  color: #ccc;
  margin-right: 8px;
  font-weight: 500;
}

.rtsp-url {
  color: #409eff;
  font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
}

.camera-info {
  display: flex;
  justify-content: space-between;
  padding: 8px 16px;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: blur(10px);
  font-size: 12px;
  color: #ccc;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.device-type {
  color: #409eff;
}

.monitor-area {
  color: #67c23a;
}

.empty-cell {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: rgba(255, 255, 255, 0.3);
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-cell p {
  font-size: 14px;
  margin: 0;
  opacity: 0.7;
}

.device-sidebar {
  position: fixed;
  right: 0;
  top: 0;
  height: 100vh;
  width: 400px;
  background: linear-gradient(180deg, rgba(10, 14, 26, 0.95) 0%, rgba(15, 20, 25, 0.98) 100%);
  backdrop-filter: blur(25px);
  border-left: 2px solid rgba(0, 123, 255, 0.3);
  transition: transform 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  z-index: 200;
  box-shadow: -15px 0 50px rgba(0, 0, 0, 0.6);
}

.device-sidebar.collapsed {
  transform: translateX(400px);
}

.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 28px;
  border-bottom: 2px solid rgba(0, 123, 255, 0.2);
  background: linear-gradient(90deg, rgba(0, 123, 255, 0.1) 0%, rgba(0, 123, 255, 0.05) 100%);
}

.sidebar-title {
  display: flex;
  align-items: center;
  gap: 16px;
}

.title-icon {
  width: 40px;
  height: 40px;
  background: linear-gradient(45deg, #007bff, #0056b3);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(0, 123, 255, 0.3);
}

.title-icon .el-icon {
  font-size: 20px;
  color: #ffffff;
}

.title-text h3 {
  margin: 0 0 2px 0;
  color: #ffffff;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.title-subtitle {
  font-size: 10px;
  color: #8892b0;
  font-weight: 400;
  letter-spacing: 1.5px;
  text-transform: uppercase;
}

.collapse-btn {
  color: #ffffff !important;
  background: rgba(255, 255, 255, 0.1) !important;
  border: 1px solid rgba(255, 255, 255, 0.2) !important;
  border-radius: 8px !important;
  transition: all 0.3s ease !important;
}

.collapse-btn:hover {
  background: rgba(0, 123, 255, 0.2) !important;
  border-color: rgba(0, 123, 255, 0.5) !important;
  transform: scale(1.05) !important;
}

/* 动画效果 */
@keyframes pulse {
  0%, 100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.8;
    transform: scale(1.1);
  }
}

@keyframes slideInRight {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

@keyframes fadeInUp {
  from {
    transform: translateY(20px);
    opacity: 0;
  }
  to {
    transform: translateY(0);
    opacity: 1;
  }
}

.camera-cell {
  animation: fadeInUp 0.6s ease-out;
}

.device-sidebar {
  animation: slideInRight 0.5s ease-out;
}

/* 响应式设计 */
@media (max-width: 1600px) {
  .monitor-main.sidebar-open {
    margin-right: 350px;
  }

  .device-sidebar {
    width: 350px;
  }

  .device-sidebar.collapsed {
    transform: translateX(350px);
  }
}

@media (max-width: 1200px) {
  .monitor-header {
    padding: 16px 24px;
    height: 80px;
  }

  .system-info h1 {
    font-size: 20px;
  }

  .status-indicators {
    gap: 20px;
  }

  .indicator-group {
    gap: 16px;
  }

  .control-panel {
    gap: 16px;
  }
}

.sidebar-content {
  padding: 24px;
  height: calc(100vh - 80px);
  display: flex;
  flex-direction: column;
}

.camera-filter {
  margin-bottom: 20px;
}

.camera-stats {
  display: flex;
  justify-content: space-between;
  margin-bottom: 20px;
  padding: 16px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.stat-item {
  text-align: center;
}

.stat-label {
  display: block;
  font-size: 12px;
  color: #ccc;
  margin-bottom: 4px;
}

.stat-value {
  display: block;
  font-size: 18px;
  font-weight: 600;
  color: #fff;
}

.stat-value.online {
  color: #67c23a;
}

.stat-value.offline {
  color: #f56c6c;
}

.camera-list {
  flex: 1;
  overflow-y: auto;
  margin-bottom: 16px;
}

.camera-item {
  padding: 16px;
  margin-bottom: 12px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.camera-item:hover {
  background: rgba(255, 255, 255, 0.1);
  transform: translateX(4px);
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
}

.camera-item.active {
  background: rgba(64, 158, 255, 0.2);
  border-color: #409eff;
  box-shadow: 0 4px 20px rgba(64, 158, 255, 0.3);
}

.camera-item.offline {
  opacity: 0.6;
  background: rgba(245, 108, 108, 0.1);
}

.camera-item-content {
  display: flex;
  align-items: center;
  gap: 12px;
}

.camera-avatar {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: rgba(64, 158, 255, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #409eff;
  font-size: 18px;
}

.camera-item-info {
  flex: 1;
}

.camera-item-name {
  color: #fff;
  font-weight: 600;
  margin-bottom: 6px;
  font-size: 14px;
}

.camera-item-details {
  display: flex;
  gap: 8px;
  font-size: 12px;
}

.device-type {
  color: #409eff;
  background: rgba(64, 158, 255, 0.1);
  padding: 2px 8px;
  border-radius: 6px;
}

.area-name {
  color: #67c23a;
  background: rgba(103, 194, 58, 0.1);
  padding: 2px 8px;
  border-radius: 6px;
}

.camera-item-status {
  display: flex;
  align-items: center;
  font-size: 18px;
}

.camera-item-status.ONLINE {
  color: #67c23a;
}

.camera-item-status.OFFLINE {
  color: #f56c6c;
}

.camera-item-status.ERROR {
  color: #e6a23c;
}

.pagination-wrapper {
  padding: 16px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  justify-content: center;
}

/* 现代化滚动条样式 */
.camera-list::-webkit-scrollbar {
  width: 8px;
}

.camera-list::-webkit-scrollbar-track {
  background: rgba(255, 255, 255, 0.05);
  border-radius: 4px;
}

.camera-list::-webkit-scrollbar-thumb {
  background: rgba(64, 158, 255, 0.3);
  border-radius: 4px;
  transition: background 0.3s ease;
}

.camera-list::-webkit-scrollbar-thumb:hover {
  background: rgba(64, 158, 255, 0.5);
}

/* 分页组件样式覆盖 */
.pagination-wrapper :deep(.el-pagination) {
  --el-pagination-bg-color: transparent;
  --el-pagination-text-color: #fff;
  --el-pagination-border-radius: 8px;
}

.pagination-wrapper :deep(.el-pager li) {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #fff;
  margin: 0 4px;
  border-radius: 6px;
}

.pagination-wrapper :deep(.el-pager li.is-active) {
  background: #409eff;
  border-color: #409eff;
  color: #fff;
}

.pagination-wrapper :deep(.btn-prev),
.pagination-wrapper :deep(.btn-next) {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #fff;
  border-radius: 6px;
}

.pagination-wrapper :deep(.btn-prev:hover),
.pagination-wrapper :deep(.btn-next:hover) {
  background: rgba(64, 158, 255, 0.2);
  border-color: #409eff;
}
</style>
