<template>
  <div class="attendance-records">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>📋 考勤记录管理</h2>
      <p>查看和管理所有考勤记录，包括成功签到、超时未到、识别失败和缺席记录</p>
    </div>

    <!-- 筛选条件 -->
    <el-card class="filter-card" shadow="never">
      <div class="filter-row">
        <el-form :model="filterForm" inline>
          <el-form-item label="会话名称">
            <el-select v-model="filterForm.sessionId" placeholder="选择会话" clearable style="width: 200px">
              <el-option
                v-for="session in sessions"
                :key="session.id"
                :label="session.name"
                :value="session.id"
              />
            </el-select>
          </el-form-item>

          <el-form-item label="考勤状态">
            <el-select v-model="filterForm.status" placeholder="选择状态" clearable style="width: 150px">
              <el-option label="签到成功" value="SUCCESS" />
              <el-option label="超时未到" value="TIMEOUT" />
              <el-option label="识别失败" value="FAILED" />
              <el-option label="缺席" value="ABSENT" />
            </el-select>
          </el-form-item>

          <el-form-item label="人员姓名">
            <el-input v-model="filterForm.personName" placeholder="输入人员姓名" style="width: 150px" />
          </el-form-item>

          <el-form-item label="时间范围">
            <el-date-picker
              v-model="filterForm.dateRange"
              type="datetimerange"
              range-separator="至"
              start-placeholder="开始时间"
              end-placeholder="结束时间"
              format="YYYY-MM-DD HH:mm"
              value-format="YYYY-MM-DD HH:mm:ss"
              style="width: 350px"
            />
          </el-form-item>

          <el-form-item>
            <el-button type="primary" @click="handleSearch" :loading="loading">
              <el-icon><Search /></el-icon>
              查询
            </el-button>
            <el-button @click="resetFilter">
              <el-icon><Refresh /></el-icon>
              重置
            </el-button>
          </el-form-item>
        </el-form>
      </div>
    </el-card>

    <!-- 统计卡片 -->
    <div class="stats-row">
      <el-card class="stat-card success">
        <div class="stat-content">
          <div class="stat-icon">✅</div>
          <div class="stat-info">
            <div class="stat-number">{{ stats.success }}</div>
            <div class="stat-label">签到成功</div>
          </div>
        </div>
      </el-card>

      <el-card class="stat-card timeout">
        <div class="stat-content">
          <div class="stat-icon">⏰</div>
          <div class="stat-info">
            <div class="stat-number">{{ stats.timeout }}</div>
            <div class="stat-label">超时未到</div>
          </div>
        </div>
      </el-card>

      <el-card class="stat-card failed">
        <div class="stat-content">
          <div class="stat-icon">❌</div>
          <div class="stat-info">
            <div class="stat-number">{{ stats.failed }}</div>
            <div class="stat-label">识别失败</div>
          </div>
        </div>
      </el-card>

      <el-card class="stat-card absent">
        <div class="stat-content">
          <div class="stat-icon">🚫</div>
          <div class="stat-info">
            <div class="stat-number">{{ stats.absent }}</div>
            <div class="stat-label">缺席</div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 考勤记录表格 -->
    <el-card class="table-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span>考勤记录列表</span>
          <div class="header-actions">
            <el-button type="success" size="small" @click="exportRecords">
              <el-icon><Download /></el-icon>
              导出记录
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        :data="records"
        v-loading="loading"
        stripe
        border
        style="width: 100%"
        :default-sort="{ prop: 'detected_at', order: 'descending' }"
      >
        <el-table-column prop="id" label="ID" width="70" align="center" />

        <el-table-column prop="session_name" label="会话名称" min-width="180" show-overflow-tooltip />

        <el-table-column prop="person_name" label="人员信息" width="140">
          <template #default="{ row }">
            <div class="person-info">
              <div class="person-name">{{ row.person_name }}</div>
              <div class="person-number">{{ row.person_number }}</div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="status" label="考勤状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag
              :type="getStatusTagType(row.status)"
              :effect="row.status === 'SUCCESS' ? 'dark' : 'plain'"
              size="small"
            >
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="confidence_score" label="置信度" width="140">
          <template #default="{ row }">
            <div v-if="row.status === 'SUCCESS' && row.confidence_score" class="confidence-info">
              <el-progress
                :percentage="Math.round(row.confidence_score * 100)"
                :color="getConfidenceColor(row.confidence_score)"
                :stroke-width="6"
                text-inside
                :show-text="false"
              />
              <div class="confidence-text">
                {{ Math.round(row.confidence_score * 100) }}%
                <span class="confidence-level">({{ row.confidence_level_display || getConfidenceLevelText(row.confidence_score) }})</span>
              </div>
            </div>
            <span v-else class="no-confidence">-</span>
          </template>
        </el-table-column>

        <el-table-column prop="camera_name" label="摄像头" width="120">
          <template #default="{ row }">
            <span v-if="row.camera_name">{{ row.camera_name }}</span>
            <el-tag v-else type="info" size="small">无摄像头</el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="detected_at" label="记录时间" width="160">
          <template #default="{ row }">
            <div class="time-info">
              <div class="date">{{ formatDate(row.detected_at) }}</div>
              <div class="time">{{ formatTime(row.detected_at) }}</div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="80" fixed="right" align="center">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="viewDetail(row)">
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadRecords"
          @current-change="loadRecords"
        />
      </div>
    </el-card>

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialog.visible"
      title="考勤记录详情"
      width="600px"
    >
      <div v-if="detailDialog.record" class="record-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="记录ID">{{ detailDialog.record.id }}</el-descriptions-item>
          <el-descriptions-item label="会话名称">{{ detailDialog.record.session_name }}</el-descriptions-item>
          <el-descriptions-item label="人员姓名">{{ detailDialog.record.person_name }}</el-descriptions-item>
          <el-descriptions-item label="人员编号">{{ detailDialog.record.person_number }}</el-descriptions-item>
          <el-descriptions-item label="考勤状态">
            <el-tag :type="getStatusTagType(detailDialog.record.status)">
              {{ getStatusText(detailDialog.record.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="摄像头">
            {{ detailDialog.record.camera_name || '无摄像头' }}
          </el-descriptions-item>
          <el-descriptions-item label="置信度分数" v-if="detailDialog.record.status === 'SUCCESS'">
            {{ (detailDialog.record.confidence_score * 100).toFixed(1) }}%
          </el-descriptions-item>
          <el-descriptions-item label="置信度等级" v-if="detailDialog.record.status === 'SUCCESS'">
            {{ detailDialog.record.confidence_level_display }}
          </el-descriptions-item>
          <el-descriptions-item label="记录时间">{{ formatDateTime(detailDialog.record.detected_at) }}</el-descriptions-item>
          <el-descriptions-item label="处理耗时" v-if="detailDialog.record.processing_time">
            {{ detailDialog.record.processing_time.toFixed(3) }}秒
          </el-descriptions-item>
        </el-descriptions>

        <!-- 人脸位置信息 -->
        <div v-if="detailDialog.record.face_location && Object.keys(detailDialog.record.face_location).length > 0" class="face-location">
          <h4>人脸位置信息</h4>
          <el-descriptions :column="4" size="small" border>
            <el-descriptions-item label="左">{{ detailDialog.record.face_location.left }}</el-descriptions-item>
            <el-descriptions-item label="上">{{ detailDialog.record.face_location.top }}</el-descriptions-item>
            <el-descriptions-item label="右">{{ detailDialog.record.face_location.right }}</el-descriptions-item>
            <el-descriptions-item label="下">{{ detailDialog.record.face_location.bottom }}</el-descriptions-item>
          </el-descriptions>
        </div>

        <!-- 抓拍图像 -->
        <div v-if="detailDialog.record.captured_image || detailDialog.record.image_base64" class="captured-image">
          <h4>抓拍图像</h4>
          <el-image
            :src="detailDialog.record.captured_image || `data:image/jpeg;base64,${detailDialog.record.image_base64}`"
            style="width: 200px; height: 200px"
            fit="cover"
            :preview-src-list="[detailDialog.record.captured_image || `data:image/jpeg;base64,${detailDialog.record.image_base64}`]"
          />
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Download } from '@element-plus/icons-vue'

// 响应式数据
const loading = ref(false)
const records = ref([])
const sessions = ref([])

// 筛选表单
const filterForm = reactive({
  sessionId: '',
  status: '',
  personName: '',
  dateRange: []
})

// 分页
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 统计数据
const stats = reactive({
  success: 0,
  timeout: 0,
  failed: 0,
  absent: 0
})

// 详情对话框
const detailDialog = reactive({
  visible: false,
  record: null
})

// 加载会话列表
const loadSessions = async () => {
  try {
    // 只加载有考勤记录的会话
    const response = await fetch('/api/v1/smart-attendance/api/sessions/?has_records=true')
    if (response.ok) {
      const data = await response.json()
      sessions.value = data.results || data
    }
  } catch (error) {
    console.error('加载会话列表失败:', error)
  }
}

// 加载考勤记录
const loadRecords = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams({
      page: pagination.page,
      page_size: pagination.size
    })

    // 添加筛选条件
    if (filterForm.sessionId) params.append('session', filterForm.sessionId)
    if (filterForm.status) params.append('status', filterForm.status)
    if (filterForm.personName) params.append('person_name', filterForm.personName)
    if (filterForm.dateRange && filterForm.dateRange.length === 2) {
      params.append('start_time', filterForm.dateRange[0])
      params.append('end_time', filterForm.dateRange[1])
    }

    const response = await fetch(`/api/v1/smart-attendance/api/records/?${params}`)

    if (response.ok) {
      const data = await response.json()
      records.value = data.results || []
      pagination.total = data.count || 0

      // 加载统计数据
      await loadStats()
    } else {
      ElMessage.error('加载考勤记录失败')
    }
  } catch (error) {
    console.error('加载考勤记录失败:', error)
    ElMessage.error('加载考勤记录失败')
  } finally {
    loading.value = false
  }
}

// 加载统计数据
const loadStats = async () => {
  try {
    const params = new URLSearchParams()

    // 添加筛选条件
    if (filterForm.sessionId) params.append('session', filterForm.sessionId)
    if (filterForm.status) params.append('status', filterForm.status)
    if (filterForm.personName) params.append('person_name', filterForm.personName)
    if (filterForm.dateRange && filterForm.dateRange.length === 2) {
      params.append('start_time', filterForm.dateRange[0])
      params.append('end_time', filterForm.dateRange[1])
    }

    const response = await fetch(`/api/v1/smart-attendance/api/records/stats/?${params}`)
    if (response.ok) {
      const data = await response.json()
      stats.success = data.success || 0
      stats.timeout = data.timeout || 0
      stats.failed = data.failed || 0
      stats.absent = data.absent || 0
    } else {
      // 如果API不存在，回退到本地计算
      updateStatsFromRecords()
    }
  } catch (error) {
    console.error('加载统计数据失败:', error)
    // 回退到本地计算
    updateStatsFromRecords()
  }
}

// 从当前记录更新统计数据（回退方案）
const updateStatsFromRecords = () => {
  stats.success = records.value.filter(r => r.status === 'SUCCESS').length
  stats.timeout = records.value.filter(r => r.status === 'TIMEOUT').length
  stats.failed = records.value.filter(r => r.status === 'FAILED').length
  stats.absent = records.value.filter(r => r.status === 'ABSENT').length
}

// 处理搜索按钮点击
const handleSearch = () => {
  // 重置到第一页
  pagination.page = 1

  // 执行搜索
  loadRecords()
}

// 重置筛选条件
const resetFilter = () => {
  filterForm.sessionId = ''
  filterForm.status = ''
  filterForm.personName = ''
  filterForm.dateRange = []
  pagination.page = 1

  loadRecords()
}

// 获取状态标签类型
const getStatusTagType = (status) => {
  const typeMap = {
    'SUCCESS': 'success',
    'TIMEOUT': 'warning',
    'FAILED': 'danger',
    'ABSENT': 'info'
  }
  return typeMap[status] || 'info'
}

// 获取状态文本
const getStatusText = (status) => {
  const textMap = {
    'SUCCESS': '签到成功',
    'TIMEOUT': '超时未到',
    'FAILED': '识别失败',
    'ABSENT': '缺席'
  }
  return textMap[status] || status
}

// 获取置信度颜色
const getConfidenceColor = (score) => {
  if (score >= 0.8) return '#67c23a'
  if (score >= 0.6) return '#e6a23c'
  return '#f56c6c'
}

// 格式化日期时间
const formatDateTime = (dateTime) => {
  if (!dateTime) return '-'
  return new Date(dateTime).toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

// 格式化日期
const formatDate = (dateTime) => {
  if (!dateTime) return '-'
  return new Date(dateTime).toLocaleDateString('zh-CN', {
    month: '2-digit',
    day: '2-digit'
  })
}

// 格式化时间
const formatTime = (dateTime) => {
  if (!dateTime) return '-'
  return new Date(dateTime).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

// 获取置信度等级文本
const getConfidenceLevelText = (score) => {
  if (score >= 0.8) return '高'
  if (score >= 0.6) return '中'
  return '低'
}

// 查看详情
const viewDetail = (record) => {
  detailDialog.record = record
  detailDialog.visible = true
}

// 导出记录
const exportRecords = async () => {
  try {
    ElMessage.info('正在导出考勤记录...')

    const params = new URLSearchParams()
    if (filterForm.sessionId) params.append('session', filterForm.sessionId)
    if (filterForm.status) params.append('status', filterForm.status)
    if (filterForm.personName) params.append('person_name', filterForm.personName)
    if (filterForm.dateRange && filterForm.dateRange.length === 2) {
      params.append('start_time', filterForm.dateRange[0])
      params.append('end_time', filterForm.dateRange[1])
    }
    params.append('export', 'true')

    const response = await fetch(`/api/v1/smart-attendance/api/records/?${params}`)
    if (response.ok) {
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `考勤记录_${new Date().toISOString().slice(0, 10)}.xlsx`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
      ElMessage.success('导出成功')
    } else {
      ElMessage.error('导出失败')
    }
  } catch (error) {
    console.error('导出失败:', error)
    ElMessage.error('导出失败')
  }
}

// 组件挂载时加载数据
onMounted(() => {
  loadSessions()
  loadRecords()
})
</script>

<style scoped>
.attendance-records {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100vh;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 24px;
  font-weight: 600;
}

.page-header p {
  margin: 0;
  color: #606266;
  font-size: 14px;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}

.stat-card {
  border: none;
  border-radius: 8px;
  overflow: hidden;
}

.stat-card.success {
  background: linear-gradient(135deg, #67c23a, #85ce61);
  color: white;
}

.stat-card.timeout {
  background: linear-gradient(135deg, #e6a23c, #ebb563);
  color: white;
}

.stat-card.failed {
  background: linear-gradient(135deg, #f56c6c, #f78989);
  color: white;
}

.stat-card.absent {
  background: linear-gradient(135deg, #909399, #a6a9ad);
  color: white;
}

.stat-content {
  display: flex;
  align-items: center;
  padding: 20px;
}

.stat-icon {
  font-size: 32px;
  margin-right: 16px;
}

.stat-info {
  flex: 1;
}

.stat-number {
  font-size: 28px;
  font-weight: bold;
  line-height: 1;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  opacity: 0.9;
}

.table-card {
  border-radius: 8px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.person-info {
  line-height: 1.3;
}

.person-name {
  font-weight: 500;
  color: #303133;
  font-size: 14px;
}

.person-number {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.confidence-info {
  text-align: left;
}

.confidence-text {
  font-size: 12px;
  margin-top: 4px;
  color: #303133;
}

.confidence-level {
  color: #909399;
  font-size: 11px;
}

.no-confidence {
  color: #c0c4cc;
  font-style: italic;
  text-align: center;
}

.time-info {
  line-height: 1.3;
}

.time-info .date {
  font-size: 13px;
  color: #303133;
}

.time-info .time {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.record-detail {
  padding: 16px 0;
}

.face-location {
  margin-top: 20px;
}

.face-location h4 {
  margin: 0 0 12px 0;
  color: #303133;
  font-size: 16px;
}

.captured-image {
  margin-top: 20px;
  text-align: center;
}

.captured-image h4 {
  margin: 0 0 12px 0;
  color: #303133;
  font-size: 16px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .attendance-records {
    padding: 12px;
  }

  .stats-row {
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
  }

  .stat-content {
    padding: 16px;
  }

  .stat-icon {
    font-size: 24px;
    margin-right: 12px;
  }

  .stat-number {
    font-size: 20px;
  }

  .filter-row .el-form {
    width: 100%;
  }

  .filter-row .el-form-item {
    margin-bottom: 12px;
  }
}

/* 深色主题适配 */
.dark .attendance-records {
  background-color: #1a1a1a;
}

.dark .page-header h2 {
  color: #e5eaf3;
}

.dark .page-header p {
  color: #a3a6ad;
}

.dark .stat-card {
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.3);
}
</style>