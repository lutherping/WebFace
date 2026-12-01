<template>
  <div class="recognition-engines-container">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h2>识别引擎</h2>
        <p>管理人脸识别引擎和算法配置</p>
      </div>
      <div class="header-right">
        <el-button type="primary" icon="Plus" @click="handleAdd">
          新建引擎
        </el-button>
        <el-button icon="Refresh" @click="handleRefreshAll">
          刷新状态
        </el-button>
      </div>
    </div>

    <!-- 搜索区域 -->
    <el-card class="search-card">
      <el-form :model="searchForm" inline>
        <el-form-item label="引擎名称">
          <el-input
            v-model="searchForm.name"
            placeholder="请输入引擎名称"
            clearable
          />
        </el-form-item>
        <el-form-item label="引擎类型">
          <el-select v-model="searchForm.engine_type" placeholder="请选择引擎类型" clearable>
            <el-option label="Face Recognition" value="FACE_RECOGNITION" />
            <el-option label="OpenCV DNN" value="OPENCV_DNN" />
            <el-option label="dlib库" value="DLIB" />
            <el-option label="MTCNN" value="MTCNN" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择状态" clearable>
            <el-option label="启用" value="active" />
            <el-option label="禁用" value="inactive" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleSearch">
            搜索
          </el-button>
          <el-button icon="Refresh" @click="handleReset">
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 引擎列表 -->
    <el-card class="table-card">
      <el-table
        v-loading="loading"
        :data="enginesList"
        stripe
      >
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="name" label="引擎名称" min-width="150" />
        
        <el-table-column label="引擎类型" width="120">
          <template #default="{ row }">
            <el-tag :type="getEngineTypeColor(row.engine_type)">
              {{ getEngineTypeText(row.engine_type) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusColor(row.is_active)">
              <el-icon class="status-icon">
                <component :is="getStatusIcon(row.is_active)" />
              </el-icon>
              {{ getStatusText(row.is_active) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="配置参数" width="200">
          <template #default="{ row }">
            <div class="config-metrics">
              <div class="metric-item">
                <span class="metric-label">置信度阈值:</span>
                <el-progress
                  :percentage="Math.round(row.confidence_threshold * 100)"
                  :stroke-width="6"
                  :color="getPerformanceColor(row.confidence_threshold)"
                />
              </div>
              <div class="metric-item">
                <span class="metric-label">最大人脸数:</span>
                <span class="metric-value">{{ row.max_faces_per_frame || 10 }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="超时配置" width="150">
          <template #default="{ row }">
            <div class="timeout-config">
              <div class="config-item">
                <span class="config-label">检测超时:</span>
                <span class="config-value">{{ row.detection_timeout || 30 }}s</span>
              </div>
              <div class="config-item">
                <span class="config-label">处理超时:</span>
                <span class="config-value">{{ row.processing_timeout || 10 }}s</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="updated_at" label="更新时间" width="160">
          <template #default="{ row }">
            {{ formatDate(row.updated_at) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <el-button-group>
              <el-button size="small" icon="Setting" @click="handleConfig(row)">
                配置
              </el-button>
              <el-button size="small" icon="Monitor" @click="handleMonitor(row)">
                监控
              </el-button>
              <el-button
                size="small"
                :type="row.is_active ? 'warning' : 'success'"
                :icon="row.is_active ? 'VideoPause' : 'VideoPlay'"
                @click="handleToggleStatus(row)"
              >
                {{ row.is_active ? '禁用' : '启用' }}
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
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 新增/编辑引擎对话框 -->
    <EngineFormDialog
      v-model="dialogVisible"
      :engine-data="currentEngine"
      :is-edit="isEdit"
      @success="handleFormSuccess"
    />

    <!-- 引擎配置对话框 -->
    <EngineConfigDialog
      v-model="configDialogVisible"
      :engine-data="currentEngine"
      @success="handleConfigSuccess"
    />

    <!-- 引擎监控对话框 -->
    <EngineMonitorDialog
      v-model="monitorDialogVisible"
      :engine-data="currentEngine"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { VideoPlay, VideoPause, SuccessFilled, Warning, CircleCloseFilled } from '@element-plus/icons-vue'
import EngineFormDialog from './components/EngineFormDialog.vue'
import EngineConfigDialog from './components/EngineConfigDialog.vue'
import EngineMonitorDialog from './components/EngineMonitorDialog.vue'

// 响应式数据
const loading = ref(false)
const dialogVisible = ref(false)
const configDialogVisible = ref(false)
const monitorDialogVisible = ref(false)
const isEdit = ref(false)
const currentEngine = ref(null)

// 搜索表单
const searchForm = reactive({
  name: '',
  engine_type: '',
  status: ''
})

// 分页数据
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0
})

// 引擎列表
const enginesList = ref([])

// 引擎类型映射
const engineTypeMap = {
  FACE_RECOGNITION: { text: 'Face Recognition', color: 'success' },
  OPENCV_DNN: { text: 'OpenCV DNN', color: 'primary' },
  DLIB: { text: 'dlib库', color: 'warning' },
  MTCNN: { text: 'MTCNN', color: 'danger' }
}

// 状态映射
const statusMap = {
  true: { text: '启用', color: 'success', icon: SuccessFilled },
  false: { text: '禁用', color: 'info', icon: VideoPause }
}

// 方法
const getEngineTypeText = (type) => engineTypeMap[type]?.text || '未知'
const getEngineTypeColor = (type) => engineTypeMap[type]?.color || 'info'

const getStatusText = (status) => statusMap[status]?.text || '未知'
const getStatusColor = (status) => statusMap[status]?.color || 'info'
const getStatusIcon = (status) => statusMap[status]?.icon || Warning

const getPerformanceColor = (accuracy) => {
  if (accuracy >= 0.9) return '#67c23a'
  if (accuracy >= 0.8) return '#e6a23c'
  return '#f56c6c'
}

const formatDate = (dateString) => {
  if (!dateString) return '-'
  return new Date(dateString).toLocaleString('zh-CN')
}

// 加载引擎列表
const loadEnginesList = async () => {
  loading.value = true
  try {
    const response = await fetch('/api/v1/smart-attendance/api/engines/', {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json'
      }
    })
    
    if (response.ok) {
      const data = await response.json()
      enginesList.value = data.results || data || []
      pagination.total = data.count || enginesList.value.length
    } else {
      throw new Error('Failed to fetch engines')
    }
  } catch (error) {
    ElMessage.error('加载引擎列表失败')
    console.error('Load engines list error:', error)
    enginesList.value = []
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  loadEnginesList()
}

// 重置搜索
const handleReset = () => {
  Object.keys(searchForm).forEach(key => {
    searchForm[key] = ''
  })
  pagination.page = 1
  loadEnginesList()
}

// 刷新所有状态
const handleRefreshAll = async () => {
  try {
    const response = await fetch('/api/v1/smart-attendance/api/engines/refresh/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    })

    if (response.ok) {
      ElMessage.success('状态刷新成功')
      loadEnginesList()
    } else {
      throw new Error('刷新失败')
    }
  } catch (error) {
    ElMessage.error('刷新状态失败')
    console.error('Refresh error:', error)
  }
}

// 新增引擎
const handleAdd = () => {
  currentEngine.value = null
  isEdit.value = false
  dialogVisible.value = true
}

// 配置引擎
const handleConfig = (engine) => {
  currentEngine.value = engine
  configDialogVisible.value = true
}

// 监控引擎
const handleMonitor = (engine) => {
  currentEngine.value = engine
  monitorDialogVisible.value = true
}

// 切换状态
const handleToggleStatus = async (engine) => {
  try {
    const newStatus = !engine.is_active
    const action = newStatus ? '启用' : '禁用'

    await ElMessageBox.confirm(
      `确定要${action}引擎 "${engine.name}" 吗？`,
      `确认${action}`,
      {
        confirmButtonText: action,
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const response = await fetch(`/api/v1/smart-attendance/api/engines/${engine.id}/activate/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      }
    })

    if (response.ok) {
      ElMessage.success(`${action}成功`)
      loadEnginesList()
    } else {
      throw new Error(`${action}失败`)
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '操作失败')
      console.error('Toggle status error:', error)
    }
  }
}

// 删除引擎
const handleDelete = async (engine) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除引擎 "${engine.name}" 吗？删除后将无法恢复。`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const response = await fetch(`/api/v1/smart-attendance/api/engines/${engine.id}/`, {
      method: 'DELETE'
    })

    if (response.ok) {
      ElMessage.success('删除成功')
      loadEnginesList()
    } else {
      throw new Error('删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
      console.error('Delete engine error:', error)
    }
  }
}

// 分页大小变化
const handleSizeChange = (size) => {
  pagination.pageSize = size
  pagination.page = 1
  loadEnginesList()
}

// 当前页变化
const handleCurrentChange = (page) => {
  pagination.page = page
  loadEnginesList()
}

// 表单提交成功
const handleFormSuccess = () => {
  dialogVisible.value = false
  loadEnginesList()
}

// 配置成功
const handleConfigSuccess = () => {
  configDialogVisible.value = false
  loadEnginesList()
}

// 生命周期
onMounted(() => {
  loadEnginesList()
})
</script>

<style lang="scss" scoped>
.recognition-engines-container {
  padding: 20px;

  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 20px;

    .header-left {
      h2 {
        margin: 0;
        font-size: 24px;
        color: #1f2937;
      }

      p {
        margin: 8px 0 0;
        color: #6b7280;
      }
    }

    .header-right {
      display: flex;
      gap: 12px;
    }
  }

  .search-card {
    margin-bottom: 20px;
  }

  .table-card {
    .status-icon {
      margin-right: 4px;
    }

    .config-metrics, .timeout-config {
      .metric-item, .config-item {
        display: flex;
        align-items: center;
        margin-bottom: 8px;

        &:last-child {
          margin-bottom: 0;
        }

        .metric-label, .config-label {
          font-size: 12px;
          color: #666;
          margin-right: 8px;
          width: 60px;
        }

        .metric-value, .config-value {
          font-size: 12px;
          font-weight: 600;
          color: #409eff;
        }
      }
    }

    .statistics {
      .stat-item {
        display: flex;
        justify-content: space-between;
        margin-bottom: 4px;
        
        &:last-child {
          margin-bottom: 0;
        }

        .stat-label {
          font-size: 12px;
          color: #666;
        }

        .stat-value {
          font-size: 12px;
          font-weight: 600;
          color: #333;
        }
      }
    }

    .pagination-container {
      display: flex;
      justify-content: flex-end;
      margin-top: 20px;
    }
  }
}
</style> 