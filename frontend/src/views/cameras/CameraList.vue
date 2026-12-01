<template>
  <div class="camera-list-container">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h2>摄像头管理</h2>
        <p>管理监控摄像头设备和识别配置</p>
      </div>
      <div class="header-right">
        <el-button type="primary" icon="Plus" @click="handleAdd">
          添加摄像头
        </el-button>
        <el-button icon="Refresh" @click="handleRefreshAll">
          刷新状态
        </el-button>
        <el-button icon="Monitor" @click="handleOpenMonitor">
          监控大屏
        </el-button>

      </div>
    </div>

    <!-- 统计概览 - 响应式布局 -->
    <el-row :gutter="20" class="stats-overview">
      <el-col :xs="12" :sm="12" :md="6" :lg="6" :xl="6">
        <el-card class="stat-card prison-stat-card">
          <div class="stat-content">
            <div class="stat-icon online">
              <el-icon><VideoCamera /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.online }}</div>
              <div class="stat-label">在线设备</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6" :lg="6" :xl="6">
        <el-card class="stat-card prison-stat-card">
          <div class="stat-content">
            <div class="stat-icon offline">
              <el-icon><VideoPause /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.offline }}</div>
              <div class="stat-label">离线设备</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6" :lg="6" :xl="6">
        <el-card class="stat-card prison-stat-card">
          <div class="stat-content">
            <div class="stat-icon recording">
              <el-icon><VideoPlay /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.recording }}</div>
              <div class="stat-label">录制中</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6" :lg="6" :xl="6">
        <el-card class="stat-card prison-stat-card">
          <div class="stat-content">
            <div class="stat-icon total">
              <el-icon><Monitor /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total }}</div>
              <div class="stat-label">总设备数</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 搜索区域 - 响应式布局 -->
    <el-card class="search-card prison-search-card">
      <el-form :model="searchForm" class="prison-search-form">
        <el-row :gutter="16">
          <el-col :xs="24" :sm="12" :md="8" :lg="6" :xl="4">
            <el-form-item label="摄像头名称">
              <el-input
                v-model="searchForm.name"
                placeholder="请输入摄像头名称"
                clearable
                class="prison-input"
              />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8" :lg="6" :xl="4">
            <el-form-item label="设备类型">
              <el-select v-model="searchForm.device_type" placeholder="请选择设备类型" clearable class="prison-select">
                <el-option label="网络摄像头" value="network" />
                <el-option label="本地摄像头" value="local" />
                <el-option label="USB摄像头" value="usb" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8" :lg="6" :xl="4">
            <el-form-item label="IP地址">
              <el-input
                v-model="searchForm.ip_address"
                placeholder="请输入IP地址"
                clearable
                class="prison-input"
              />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8" :lg="6" :xl="4">
            <el-form-item label="状态">
              <el-select v-model="searchForm.status" placeholder="请选择状态" clearable class="prison-select">
                <el-option label="在线" value="ONLINE" />
                <el-option label="离线" value="OFFLINE" />
                <el-option label="维护中" value="MAINTENANCE" />
                <el-option label="故障" value="ERROR" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8" :lg="6" :xl="4">
            <el-form-item label="品牌">
              <el-select v-model="searchForm.brand" placeholder="请选择品牌" clearable class="prison-select">
                <el-option label="海康威视" value="HIKVISION" />
                <el-option label="大华" value="DAHUA" />
                <el-option label="宇视" value="UNIVIEW" />
                <el-option label="天地伟业" value="TIANDY" />
                <el-option label="其他" value="OTHER" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8" :lg="6" :xl="4">
            <el-form-item label=" " class="search-buttons">
              <el-button type="primary" icon="Search" @click="handleSearch" class="prison-btn-primary">
                搜索
              </el-button>
              <el-button icon="Refresh" @click="handleReset" class="prison-btn-secondary">
                重置
              </el-button>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 视图切换 -->
    <el-card class="view-controls">
      <div class="controls-header">
        <span class="controls-title">摄像头列表</span>
        <div class="view-actions">
          <el-button-group>
            <el-button 
              :type="viewMode === 'grid' ? 'primary' : ''"
              icon="Grid"
              @click="viewMode = 'grid'"
            >
              网格视图
            </el-button>
            <el-button 
              :type="viewMode === 'table' ? 'primary' : ''"
              icon="List"
              @click="viewMode = 'table'"
            >
              列表视图
            </el-button>
          </el-button-group>
        </div>
      </div>

      <!-- 网格视图 - 响应式网格布局 -->
      <div v-if="viewMode === 'grid'" class="camera-grid prison-camera-grid">
        <div
          v-for="camera in cameraList"
          :key="camera.id"
          class="camera-card prison-camera-card"
          :class="{
            online: camera.status === 'ONLINE',
            offline: camera.status === 'OFFLINE',
            error: camera.status === 'ERROR'
          }"
        >
          <div class="camera-preview">
            <!-- 预览图像 -->
            <img
              v-if="previewImages[camera.id]"
              :src="previewImages[camera.id]"
              :alt="camera.name"
              class="preview-image"
              @error="handleImageError"
            />
            <div v-else class="no-preview">
              <el-icon><VideoCamera /></el-icon>
              <span>{{ previewStates[camera.id]?.loading ? '加载中...' : '点击预览' }}</span>
            </div>

            <!-- 预览控制遮罩 -->
            <div class="preview-overlay">
              <!-- 状态指示器 -->
              <div class="status-indicator" :class="camera.status.toLowerCase()">
                <el-icon>
                  <component :is="getStatusIcon(camera.status)" />
                </el-icon>
              </div>

              <!-- 预览控制按钮 -->
              <div class="preview-controls">
                <el-button-group>
                  <el-button
                    size="small"
                    type="primary"
                    icon="Refresh"
                    :loading="previewStates[camera.id]?.refreshing"
                    @click="refreshCover(camera)"
                  >
                    刷新封面
                  </el-button>
                </el-button-group>
              </div>

              <!-- 操作按钮 -->
              <div class="camera-actions">
                <el-button-group>
                  <el-button size="small" icon="View" @click="handlePreview(camera)">
                    全屏
                  </el-button>
                  <el-button size="small" icon="Setting" @click="handleConfig(camera)">
                    配置
                  </el-button>
                </el-button-group>
              </div>
            </div>
          </div>
          
          <div class="camera-info">
            <h4 class="camera-name">{{ camera.name }}</h4>
            <p class="camera-location">{{ camera.description || '未设置描述' }}</p>
            <div class="camera-details">
              <el-tag :type="getDeviceTypeColor(camera.device_type)" size="small">
                {{ getDeviceTypeText(camera.device_type) }}
              </el-tag>
              <el-tag :type="getBrandColor(camera.brand)" size="small">
                {{ getBrandText(camera.brand) }}
              </el-tag>
              <span class="resolution">{{ camera.resolution || '未知分辨率' }}</span>
            </div>
            
            <div class="camera-controls">
              <el-button-group>
                <el-button
                  size="small"
                  :type="camera.status === 'ONLINE' ? 'warning' : 'success'"
                  @click="handleToggleStatus(camera)"
                >
                  {{ camera.status === 'ONLINE' ? '停用' : '启用' }}
                </el-button>
                <el-button size="small" @click="handleEdit(camera)">
                  编辑
                </el-button>
                <el-button 
                  size="small" 
                  type="danger" 
                  @click="handleDelete(camera)"
                >
                  删除
                </el-button>
              </el-button-group>
            </div>
          </div>
        </div>
      </div>

      <!-- 表格视图 -->
      <el-table
        v-if="viewMode === 'table'"
        v-loading="loading"
        :data="cameraList"
        stripe
      >
        <el-table-column type="index" label="序号" width="60" />
        
        <el-table-column label="预览" width="140">
          <template #default="{ row }">
            <div class="preview-thumbnail-container">
              <div class="preview-thumbnail" @click="handlePreview(row)">
                <img
                  v-if="previewImages[row.id]"
                  :src="previewImages[row.id]"
                  :alt="row.name"
                  class="thumbnail-image"
                />
                <div v-else class="no-thumbnail">
                  <el-icon><VideoCamera /></el-icon>
                </div>
              </div>
              <div class="thumbnail-controls">
                <el-button-group size="small">
                  <el-button
                    type="primary"
                    icon="Refresh"
                    :loading="previewStates[row.id]?.refreshing"
                    @click="refreshCover(row)"
                    :disabled="row.status !== 'ONLINE'"
                    :title="row.status !== 'ONLINE' ? '摄像头未启用，无法刷新封面' : '刷新封面'"
                  />
                </el-button-group>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="name" label="摄像头名称" min-width="150" />
        <el-table-column prop="device_id" label="设备编号" min-width="120" />

        <el-table-column label="设备类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getDeviceTypeColor(row.device_type)" size="small">
              {{ getDeviceTypeText(row.device_type) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="品牌" width="120">
          <template #default="{ row }">
            <el-tag :type="getBrandColor(row.brand)">
              {{ getBrandText(row.brand) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusColor(row.status)">
              <el-icon class="status-icon">
                <component :is="getStatusIcon(row.status)" />
              </el-icon>
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="resolution" label="分辨率" width="120" />

        <el-table-column label="连接地址" width="180">
          <template #default="{ row }">
            <span v-if="row.device_type === 'network'">{{ row.ip_address || '-' }}</span>
            <span v-else-if="row.device_type === 'local'">{{ row.device_path || '-' }}</span>
            <span v-else-if="row.device_type === 'usb'">{{ row.usb_device_id || '-' }}</span>
            <span v-else>-</span>
          </template>
        </el-table-column>

        <el-table-column prop="fps" label="帧率" width="80" />
        <el-table-column prop="port" label="端口" width="80" />

        <el-table-column prop="last_heartbeat" label="最后心跳" width="160">
          <template #default="{ row }">
            {{ formatDate(row.last_heartbeat) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <el-button-group>
              <el-button size="small" icon="View" @click="handlePreview(row)">
                预览
              </el-button>
              <el-button size="small" icon="Setting" @click="handleConfig(row)">
                配置
              </el-button>
              <el-button size="small" icon="Edit" @click="handleEdit(row)">
                编辑
              </el-button>
              <el-button 
                size="small" 
                type="danger" 
                icon="Delete" 
                @click="handleDelete(row)"
              >
                删除
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:currentPage="pagination.page"
          v-model:pageSize="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[12, 24, 48, 96]"
          :layout="'total, sizes, prev, pager, next, jumper'"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 新增/编辑摄像头对话框 -->
    <CameraFormDialog
      v-model="dialogVisible"
      :camera-data="currentCamera"
      :is-edit="isEdit"
      @success="handleFormSuccess"
    />

    <!-- 摄像头预览对话框 -->
    <CameraPreviewDialog
      v-model="previewDialogVisible"
      :camera-data="currentCamera"
    />

    <!-- 摄像头配置对话框 -->
    <CameraConfigDialog
      v-model="configDialogVisible"
      :camera-data="currentCamera"
      @success="handleConfigSuccess"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  VideoCamera, 
  VideoPause, 
  VideoPlay, 
  Monitor,
  SuccessFilled,
  Warning,
  CircleCloseFilled
} from '@element-plus/icons-vue'
import CameraFormDialog from './components/CameraFormDialog.vue'
import CameraPreviewDialog from './components/CameraPreviewDialog.vue'
import CameraConfigDialog from './components/CameraConfigDialog.vue'

// 响应式数据
const loading = ref(false)
const viewMode = ref('grid')
const dialogVisible = ref(false)
const previewDialogVisible = ref(false)
const configDialogVisible = ref(false)
const isEdit = ref(false)
const currentCamera = ref(null)

// 搜索表单
const searchForm = reactive({
  name: '',
  device_type: '',
  ip_address: '',
  status: '',
  brand: ''
})

// 分页数据
const pagination = reactive({
  page: 1,
  pageSize: 12,
  total: 0
})

// 摄像头列表
const cameraList = ref([])

// 预览状态管理
const previewStates = ref({})
const previewImages = ref({})
const previewIntervals = ref(new Map())

// 统计数据
const stats = reactive({
  online: 0,
  offline: 0,
  recording: 0,
  total: 0
})

// 设备类型映射
const deviceTypeMap = {
  network: { text: '网络', color: 'primary' },
  local: { text: '本地', color: 'success' },
  usb: { text: 'USB', color: 'warning' }
}

// 品牌映射
const brandMap = {
  HIKVISION: { text: '海康威视', color: 'primary' },
  DAHUA: { text: '大华', color: 'success' },
  UNIVIEW: { text: '宇视', color: 'warning' },
  TIANDY: { text: '天地伟业', color: 'info' },
  OTHER: { text: '其他', color: '' }
}

// 状态映射
const statusMap = {
  ONLINE: { text: '在线', color: 'success', icon: SuccessFilled },
  OFFLINE: { text: '离线', color: 'info', icon: VideoPause },
  MAINTENANCE: { text: '维护中', color: 'warning', icon: Warning },
  ERROR: { text: '故障', color: 'danger', icon: CircleCloseFilled }
}

// 方法
const getDeviceTypeText = (deviceType) => deviceTypeMap[deviceType]?.text || '未知'
const getDeviceTypeColor = (deviceType) => deviceTypeMap[deviceType]?.color || 'info'

const getBrandText = (brand) => brandMap[brand]?.text || '未知品牌'
const getBrandColor = (brand) => brandMap[brand]?.color || 'info'

const getStatusText = (status) => statusMap[status]?.text || '未知'
const getStatusColor = (status) => statusMap[status]?.color || 'info'
const getStatusIcon = (status) => statusMap[status]?.icon || Warning

const formatDate = (dateString) => {
  if (!dateString) return '-'
  return new Date(dateString).toLocaleString('zh-CN')
}

// 加载摄像头列表
const loadCameraList = async () => {
  loading.value = true
  try {
    const response = await fetch('/api/v1/cameras/cameras/', {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json'
      }
    })
    
    if (response.ok) {
      const data = await response.json()
      // 确保 cameraList.value 始终是数组
      if (Array.isArray(data)) {
        cameraList.value = data
        pagination.total = data.length
      } else if (data.results && Array.isArray(data.results)) {
        cameraList.value = data.results
        pagination.total = data.count || data.results.length
      } else {
        cameraList.value = []
        pagination.total = 0
      }
      
      // 更新统计数据
      updateStats()

      // 加载封面图
      await loadCameraCovers()
    } else {
      throw new Error('Failed to fetch cameras')
    }
  } catch (error) {
    ElMessage.error('加载摄像头列表失败')
    console.error('Load camera list error:', error)
    cameraList.value = []
    pagination.total = 0
  } finally {
    loading.value = false
  }
}

// 更新统计数据
const updateStats = () => {
  if (!Array.isArray(cameraList.value)) {
    cameraList.value = []
  }
  stats.online = cameraList.value.filter(camera => camera.status === 'ONLINE').length
  stats.offline = cameraList.value.filter(camera => camera.status === 'OFFLINE').length
  stats.recording = cameraList.value.filter(camera => camera.status === 'ONLINE').length
  stats.total = cameraList.value.length
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  loadCameraList()
}

// 重置搜索
const handleReset = () => {
  Object.keys(searchForm).forEach(key => {
    searchForm[key] = ''
  })
  pagination.page = 1
  loadCameraList()
}

// 刷新所有状态
const handleRefreshAll = async () => {
  try {
    const response = await fetch('/api/v1/cameras/cameras/refresh/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    })

    if (response.ok) {
      ElMessage.success('状态刷新成功')
      loadCameraList()
    } else {
      throw new Error('刷新失败')
    }
  } catch (error) {
    ElMessage.error('刷新状态失败')
    console.error('Refresh error:', error)
  }
}

// 打开监控大屏
const handleOpenMonitor = () => {
  // 打开新窗口显示监控大屏
  const monitorUrl = '/monitor'
  window.open(monitorUrl, '_blank', 'width=1920,height=1080,fullscreen=yes')
}



// 新增摄像头
const handleAdd = () => {
  currentCamera.value = null
  isEdit.value = false
  dialogVisible.value = true
}

// 编辑摄像头
const handleEdit = (camera) => {
  currentCamera.value = { ...camera }
  isEdit.value = true
  dialogVisible.value = true
}

// 预览摄像头
const handlePreview = (camera) => {
  currentCamera.value = camera
  previewDialogVisible.value = true
}

// 配置摄像头
const handleConfig = (camera) => {
  currentCamera.value = camera
  configDialogVisible.value = true
}

// 切换摄像头状态
const handleToggleStatus = async (camera) => {
  try {
    const newStatus = camera.status === 'ONLINE' ? 'OFFLINE' : 'ONLINE'
    const action = newStatus === 'ONLINE' ? '启用' : '停用'

    const response = await fetch(`/api/v1/cameras/cameras/${camera.id}/toggle_status/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ status: newStatus })
    })

    if (response.ok) {
      const data = await response.json()
      if (data.success) {
        // 成功启用，显示详细信息
        if (newStatus === 'ONLINE' && data.test_details) {
          const details = data.test_details
          let message = `${action}成功`
          if (details.connection_time) {
            message += ` (耗时: ${details.connection_time.toFixed(2)}秒)`
          }
          ElMessage.success(message)
        } else {
          ElMessage.success(`${action}成功`)
        }
        loadCameraList()
      } else {
        throw new Error(data.message || `${action}失败`)
      }
    } else {
      // 处理HTTP错误
      try {
        const errorData = await response.json()
        if (errorData.message) {
          throw new Error(errorData.message)
        } else {
          throw new Error(`${action}失败`)
        }
      } catch (parseError) {
        throw new Error(`${action}失败`)
      }
    }
  } catch (error) {
    ElMessage.error(error.message || '操作失败')
    console.error('Toggle status error:', error)
  }
}

// 切换识别功能
const handleToggleRecognition = async (camera) => {
  try {
    const response = await fetch(`/api/v1/cameras/cameras/${camera.id}/toggle_recognition/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ enable_recognition: camera.enable_recognition })
    })

    if (response.ok) {
      ElMessage.success(camera.enable_recognition ? '识别功能已启用' : '识别功能已关闭')
    } else {
      throw new Error('操作失败')
      camera.enable_recognition = !camera.enable_recognition // 回滚状态
    }
  } catch (error) {
    ElMessage.error('切换识别功能失败')
    console.error('Toggle recognition error:', error)
    camera.enable_recognition = !camera.enable_recognition // 回滚状态
  }
}

// 删除摄像头
const handleDelete = async (camera) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除摄像头 "${camera.name}" 吗？删除后将无法恢复。`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const response = await fetch(`/api/v1/cameras/cameras/${camera.id}/`, {
      method: 'DELETE'
    })

    if (response.ok) {
      ElMessage.success('删除成功')
      loadCameraList()
    } else {
      throw new Error('删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
      console.error('Delete camera error:', error)
    }
  }
}

// 图片加载错误处理
const handleImageError = (event) => {
  event.target.style.display = 'none'
  event.target.nextElementSibling.style.display = 'flex'
}

// 分页大小变化
const handleSizeChange = (size) => {
  pagination.pageSize = size
  pagination.page = 1
  loadCameraList()
}

// 当前页变化
const handleCurrentChange = (page) => {
  pagination.page = page
  loadCameraList()
}

// 表单提交成功
const handleFormSuccess = () => {
  dialogVisible.value = false
  loadCameraList()
}

// 配置成功
const handleConfigSuccess = () => {
  configDialogVisible.value = false
  loadCameraList()
}

// 刷新封面图
const refreshCover = async (camera) => {
  if (!previewStates.value[camera.id]) {
    previewStates.value[camera.id] = {}
  }

  const state = previewStates.value[camera.id]
  state.refreshing = true

  try {
    const response = await fetch(`/api/v1/cameras/cameras/${camera.id}/frame/`)
    if (response.ok) {
      const data = await response.json()
      if (data.success && data.image) {
        previewImages.value[camera.id] = data.image
        ElMessage.success(`摄像头 ${camera.name} 封面已更新`)
      } else {
        // 根据错误类型显示不同的消息
        if (data.error_type === 'camera_disabled') {
          ElMessage.warning(`摄像头 ${camera.name} 未启用，无法获取封面`)
        } else {
          throw new Error(data.error || '获取图像失败')
        }
      }
    } else {
      // 处理HTTP错误
      try {
        const errorData = await response.json()
        if (errorData.error_type === 'camera_disabled') {
          ElMessage.warning(`摄像头 ${camera.name} 未启用，无法获取封面`)
        } else {
          throw new Error(errorData.error || '网络请求失败')
        }
      } catch (parseError) {
        throw new Error('网络请求失败')
      }
    }
  } catch (error) {
    console.error(`刷新封面失败: ${camera.name}`, error)
    ElMessage.error(`刷新封面失败: ${error.message}`)
  } finally {
    state.refreshing = false
  }
}

// 加载摄像头封面图
const loadCameraCover = async (camera) => {
  if (!previewStates.value[camera.id]) {
    previewStates.value[camera.id] = {}
  }

  try {
    const response = await fetch(`/api/v1/cameras/cameras/${camera.id}/frame/`)
    if (response.ok) {
      const data = await response.json()
      if (data.success && data.image) {
        previewImages.value[camera.id] = data.image
      }
      // 如果摄像头未启用，静默处理，不显示错误消息
    }
  } catch (error) {
    // 静默处理加载封面失败，避免页面加载时显示过多错误
    console.debug(`加载封面失败: ${camera.name}`, error)
  }
}

// 清理所有预览
const cleanupAllPreviews = () => {
  // 停止所有定时器
  previewIntervals.value.forEach((interval) => {
    clearInterval(interval)
  })
  previewIntervals.value.clear()

  // 重置状态
  Object.keys(previewStates.value).forEach(cameraId => {
    if (previewStates.value[cameraId]) {
      previewStates.value[cameraId].active = false
      previewStates.value[cameraId].loading = false
    }
  })
}

// 生命周期
onMounted(() => {
  loadCameraList()

  // 定时刷新摄像头状态
  setInterval(() => {
    loadCameraList()
  }, 30000) // 每30秒刷新一次
})

// 加载摄像头列表后加载封面图
const loadCameraCovers = async () => {
  if (cameraList.value && cameraList.value.length > 0) {
    // 为每个摄像头加载封面图
    for (const camera of cameraList.value) {
      await loadCameraCover(camera)
    }
  }
}

// 组件卸载时清理
onUnmounted(() => {
  cleanupAllPreviews()
})
</script>

<style lang="scss" scoped>
// 使用标准的白色主题配色

.camera-list-container {
  padding: 20px;
  background: #f5f7fa;
  min-height: 100vh;
  color: #303133;

  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 20px;
    flex-wrap: wrap;
    gap: 16px;

    .header-left {
      h2 {
        margin: 0;
        font-size: 24px;
        color: #303133;
        font-weight: 600;
      }

      p {
        margin: 8px 0 0;
        color: #606266;
        font-size: 14px;
      }
    }

    .header-right {
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }

    // 移动端适配
    @media (max-width: 768px) {
      flex-direction: column;
      align-items: stretch;

      .header-right {
        justify-content: center;
      }
    }
  }

  .stats-overview {
    margin-bottom: 20px;

    .prison-stat-card {
      background: #ffffff;
      border: 1px solid #ebeef5;
      transition: all 0.3s ease;

      &:hover {
        border-color: #c0c4cc;
        box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
        transform: translateY(-2px);
      }

      .stat-content {
        display: flex;
        align-items: center;
        gap: 16px;
        padding: 4px;

        .stat-icon {
          width: 48px;
          height: 48px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 24px;
          color: white;
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);

          &.online {
            background: #67c23a;
          }

          &.offline {
            background: #909399;
          }

          &.recording {
            background: #409eff;
          }

          &.total {
            background: #e6a23c;
          }
        }

        .stat-info {
          flex: 1;

          .stat-value {
            font-size: 24px;
            font-weight: 700;
            color: #303133;
            line-height: 1;
          }

          .stat-label {
            font-size: 14px;
            color: #606266;
            margin-top: 4px;
            font-weight: 500;
          }
        }
      }
    }

    // 移动端适配
    @media (max-width: 768px) {
      .prison-stat-card {
        margin-bottom: 12px;

        .stat-content {
          .stat-icon {
            width: 40px;
            height: 40px;
            font-size: 20px;
          }

          .stat-info {
            .stat-value {
              font-size: 20px;
            }

            .stat-label {
              font-size: 12px;
            }
          }
        }
      }
    }
  }

  .prison-search-card {
    margin-bottom: 20px;
    background: #ffffff;
    border: 1px solid #ebeef5;

    .prison-search-form {
      .el-form-item {
        margin-bottom: 16px;

        .el-form-item__label {
          color: #606266;
          font-weight: 500;
          font-size: 14px;
        }
      }

      .prison-input,
      .prison-select {
        width: 100%;

        :deep(.el-input__wrapper) {
          background: #ffffff;
          border: 1px solid #dcdfe6;
          border-radius: 4px;

          .el-input__inner {
            color: #606266;
            font-weight: 500;

            &::placeholder {
              color: #c0c4cc;
            }
          }

          &:hover {
            border-color: #c0c4cc;
          }

          &.is-focus {
            border-color: #409eff;
            box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2);
          }
        }
      }

      .prison-select {
        :deep(.el-select__wrapper) {
          background: #ffffff;
          border: 1px solid #dcdfe6;
          border-radius: 4px;

          .el-select__selected-item {
            color: #606266;
          }

          .el-select__placeholder {
            color: #c0c4cc;
          }

          &:hover {
            border-color: #c0c4cc;
          }

          &.is-focus {
            border-color: #409eff;
            box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2);
          }
        }
      }

      .search-buttons {
        .prison-btn-primary {
          background: #409eff;
          border: 1px solid #409eff;
          color: white;
          font-weight: 600;

          &:hover {
            background: #66b1ff;
            border-color: #66b1ff;
          }
        }

        .prison-btn-secondary {
          background: #ffffff;
          border: 1px solid #dcdfe6;
          color: #606266;

          &:hover {
            background: #ecf5ff;
            border-color: #c6e2ff;
            color: #409eff;
          }
        }
      }
    }

    // 移动端适配
    @media (max-width: 768px) {
      .prison-search-form {
        .search-buttons {
          text-align: center;

          .el-button {
            width: 100%;
            margin-bottom: 8px;
          }
        }
      }
    }
  }

  .view-controls {
    .controls-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 20px;

      .controls-title {
        font-size: 16px;
        font-weight: 600;
        color: #1f2937;
      }
    }

    .prison-camera-grid {
      display: grid;
      gap: 20px;
      margin-bottom: 20px;

      // 响应式网格布局
      // 桌面端（≥1200px）：4列
      grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));

      // 平板端（768px-1199px）：2-3列
      @media (max-width: 1199px) and (min-width: 768px) {
        grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
        gap: 16px;
      }

      // 移动端（<768px）：1-2列
      @media (max-width: 767px) {
        grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
        gap: 12px;
      }

      // 小屏移动端（<480px）：单列
      @media (max-width: 479px) {
        grid-template-columns: 1fr;
        gap: 12px;
      }

      .prison-camera-card {
        background: #ffffff;
        border: 2px solid #ebeef5;
        border-radius: 8px;
        overflow: hidden;
        transition: all 0.3s ease;

        &:hover {
          box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
          transform: translateY(-2px);
          border-color: #c0c4cc;
        }

        &.online {
          border-color: #67c23a;
          box-shadow: 0 0 8px rgba(103, 194, 58, 0.2);
        }

        &.offline {
          border-color: #909399;
          box-shadow: 0 0 8px rgba(144, 147, 153, 0.2);
        }

        &.error {
          border-color: #f56c6c;
          box-shadow: 0 0 8px rgba(245, 108, 108, 0.2);
        }

        .camera-preview {
          position: relative;
          height: 200px;
          background: #f5f7fa;
          overflow: hidden;

          .preview-image {
            width: 100%;
            height: 100%;
            object-fit: cover;
            transition: transform 0.3s ease;
          }

          .no-preview {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 100%;
            color: #909399;
            font-size: 14px;

            .el-icon {
              font-size: 32px;
              margin-bottom: 8px;
            }
          }

          .preview-overlay {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.1);
            opacity: 0;
            transition: opacity 0.3s ease;
            display: flex;
            flex-direction: column;
            justify-content: space-between;

            .status-indicator {
              position: absolute;
              top: 12px;
              right: 12px;
              width: 24px;
              height: 24px;
              border-radius: 50%;
              display: flex;
              align-items: center;
              justify-content: center;
              color: white;
              font-size: 12px;
              box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);

              &.online {
                background: #67c23a;
              }

              &.offline {
                background: #909399;
              }

              &.error {
                background: #f56c6c;
              }

              &.maintenance {
                background: #e6a23c;
              }
            }

            .preview-controls {
              position: absolute;
              top: 50%;
              left: 50%;
              transform: translate(-50%, -50%);
              opacity: 0;
              transition: opacity 0.3s ease;
            }

            .camera-actions {
              position: absolute;
              bottom: 12px;
              left: 12px;
              right: 12px;
              opacity: 0;
              transition: opacity 0.3s ease;
            }
          }

          &:hover {
            .preview-overlay {
              opacity: 1;

              .preview-controls,
              .camera-actions {
                opacity: 1;
              }
            }

            .preview-image {
              transform: scale(1.05);
            }
          }
        }

        .camera-info {
          padding: 16px;

          .camera-name {
            margin: 0 0 8px;
            font-size: 16px;
            font-weight: 600;
            color: #1f2937;
          }

          .camera-location {
            margin: 0 0 12px;
            font-size: 14px;
            color: #6b7280;
          }

          .camera-details {
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 12px;

            .resolution {
              font-size: 12px;
              color: #909399;
            }
          }

          .camera-controls {
            display: flex;
            justify-content: center;
          }
        }
      }
    }

    .preview-thumbnail-container {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;

      .preview-thumbnail {
        width: 80px;
        height: 60px;
        border-radius: 4px;
        overflow: hidden;
        cursor: pointer;
        background: #f5f7fa;
        border: 2px solid transparent;
        transition: all 0.3s ease;

        &:hover {
          border-color: #409eff;
          transform: scale(1.05);
        }

        .thumbnail-image {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }

        .no-thumbnail {
          display: flex;
          align-items: center;
          justify-content: center;
          height: 100%;
          color: #909399;
          font-size: 20px;
        }
      }

      .thumbnail-controls {
        .el-button-group {
          .el-button {
            padding: 4px 8px;
            font-size: 12px;
          }
        }
      }
    }

    .status-icon {
      margin-right: 4px;
    }

    .pagination-container {
      display: flex;
      justify-content: flex-end;
      margin-top: 20px;
    }
  }
}
</style> 