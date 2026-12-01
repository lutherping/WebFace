<template>
  <el-dialog 
    v-model="visible" 
    :title="`${engineData?.name || '引擎'} 监控`" 
    width="900px"
    @close="handleClose"
  >
    <div class="monitor-container">
      <!-- 状态概览 -->
      <el-row :gutter="20" class="status-overview">
        <el-col :span="6">
          <el-card class="status-card">
            <div class="status-content">
              <div class="status-icon" :class="statusInfo.status">
                <el-icon><component :is="statusInfo.icon" /></el-icon>
              </div>
              <div class="status-info">
                <div class="status-value">{{ statusInfo.text }}</div>
                <div class="status-label">运行状态</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :span="6">
          <el-card class="status-card">
            <div class="status-content">
              <div class="status-icon processing">
                <el-icon><Timer /></el-icon>
              </div>
              <div class="status-info">
                <div class="status-value">{{ stats.processing_time }}ms</div>
                <div class="status-label">平均处理时间</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :span="6">
          <el-card class="status-card">
            <div class="status-content">
              <div class="status-icon accuracy">
                <el-icon><TrendCharts /></el-icon>
              </div>
              <div class="status-info">
                <div class="status-value">{{ (stats.accuracy * 100).toFixed(1) }}%</div>
                <div class="status-label">识别准确率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :span="6">
          <el-card class="status-card">
            <div class="status-content">
              <div class="status-icon throughput">
                <el-icon><DataAnalysis /></el-icon>
              </div>
              <div class="status-info">
                <div class="status-value">{{ stats.throughput }}</div>
                <div class="status-label">处理吞吐量</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 实时图表 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <el-card header="处理时间趋势">
            <div ref="timeChartRef" class="chart-container"></div>
          </el-card>
        </el-col>
        
        <el-col :span="12">
          <el-card header="准确率变化">
            <div ref="accuracyChartRef" class="chart-container"></div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 详细信息 -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <el-card header="资源使用情况">
            <el-descriptions :column="1" border>
              <el-descriptions-item label="CPU使用率">
                <el-progress :percentage="resourceUsage.cpu" :color="getProgressColor(resourceUsage.cpu)" />
              </el-descriptions-item>
              <el-descriptions-item label="内存使用率">
                <el-progress :percentage="resourceUsage.memory" :color="getProgressColor(resourceUsage.memory)" />
              </el-descriptions-item>
              <el-descriptions-item label="GPU使用率" v-if="resourceUsage.gpu !== null">
                <el-progress :percentage="resourceUsage.gpu" :color="getProgressColor(resourceUsage.gpu)" />
              </el-descriptions-item>
              <el-descriptions-item label="活跃连接数">
                {{ resourceUsage.connections }}
              </el-descriptions-item>
            </el-descriptions>
          </el-card>
        </el-col>
        
        <el-col :span="12">
          <el-card header="处理统计">
            <el-table :data="processStats" size="small">
              <el-table-column prop="period" label="时间段" width="100" />
              <el-table-column prop="total" label="总数" />
              <el-table-column prop="success" label="成功" />
              <el-table-column prop="failed" label="失败" />
              <el-table-column label="成功率">
                <template #default="{ row }">
                  {{ ((row.success / row.total) * 100).toFixed(1) }}%
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>
      </el-row>

      <!-- 日志记录 -->
      <el-card header="实时日志" style="margin-top: 20px;">
        <div class="log-container">
          <div 
            v-for="(log, index) in logs" 
            :key="index"
            class="log-entry"
            :class="log.level"
          >
            <span class="log-time">{{ formatTime(log.timestamp) }}</span>
            <span class="log-level">{{ log.level.toUpperCase() }}</span>
            <span class="log-message">{{ log.message }}</span>
          </div>
        </div>
      </el-card>
    </div>

    <template #footer>
      <el-button @click="handleClose">关闭</el-button>
      <el-button @click="handleRefresh" :loading="refreshing">刷新数据</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, onMounted, onUnmounted } from 'vue'
import { VideoPlay, VideoPause, Warning, Timer, TrendCharts, DataAnalysis } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  engineData: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:modelValue'])

const visible = ref(false)
const refreshing = ref(false)
const timeChartRef = ref(null)
const accuracyChartRef = ref(null)
let refreshTimer = null

const stats = reactive({
  processing_time: 125,
  accuracy: 0.94,
  throughput: '15.2/s'
})

const resourceUsage = reactive({
  cpu: 45,
  memory: 62,
  gpu: 38,
  connections: 8
})

const processStats = ref([
  { period: '最近1小时', total: 1250, success: 1198, failed: 52 },
  { period: '最近6小时', total: 7800, success: 7654, failed: 146 },
  { period: '最近24小时', total: 28600, success: 28234, failed: 366 }
])

const logs = ref([
  { timestamp: new Date(), level: 'info', message: '引擎正常运行中' },
  { timestamp: new Date(Date.now() - 5000), level: 'info', message: '处理识别请求: request_12345' },
  { timestamp: new Date(Date.now() - 10000), level: 'warn', message: '检测到低质量图像' },
  { timestamp: new Date(Date.now() - 15000), level: 'info', message: '识别成功: 张三' }
])

const statusInfo = reactive({
  status: 'running',
  text: '运行中',
  icon: 'VideoPlay'
})

const getProgressColor = (percentage) => {
  if (percentage > 80) return '#f56c6c'
  if (percentage > 60) return '#e6a23c'
  return '#67c23a'
}

const formatTime = (timestamp) => {
  return new Date(timestamp).toLocaleTimeString()
}

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    startMonitoring()
  } else {
    stopMonitoring()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const startMonitoring = () => {
  loadMonitorData()
  // 每5秒刷新一次数据
  refreshTimer = setInterval(() => {
    loadMonitorData()
  }, 5000)
}

const stopMonitoring = () => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

const loadMonitorData = async () => {
  try {
    // 模拟数据更新
    stats.processing_time = 120 + Math.random() * 20
    stats.accuracy = 0.92 + Math.random() * 0.05
    resourceUsage.cpu = 40 + Math.random() * 20
    resourceUsage.memory = 55 + Math.random() * 15
    resourceUsage.gpu = 30 + Math.random() * 25
    
    // 更新状态
    statusInfo.status = props.engineData?.status || 'running'
    statusInfo.text = statusInfo.status === 'running' ? '运行中' : '已停止'
    statusInfo.icon = statusInfo.status === 'running' ? 'VideoPlay' : 'VideoPause'
  } catch (error) {
    console.error('加载监控数据失败:', error)
  }
}

const handleRefresh = async () => {
  refreshing.value = true
  try {
    await loadMonitorData()
  } finally {
    refreshing.value = false
  }
}

const handleClose = () => {
  visible.value = false
  stopMonitoring()
}

onMounted(() => {
  if (visible.value) {
    startMonitoring()
  }
})

onUnmounted(() => {
  stopMonitoring()
})
</script>

<style scoped>
.monitor-container {
  max-height: 600px;
  overflow-y: auto;
}

.status-overview {
  margin-bottom: 20px;
}

.status-card {
  height: 100px;
}

.status-content {
  display: flex;
  align-items: center;
  height: 100%;
}

.status-icon {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 15px;
  color: white;
  font-size: 20px;
}

.status-icon.running {
  background: linear-gradient(135deg, #67c23a, #85ce61);
}

.status-icon.stopped {
  background: linear-gradient(135deg, #f56c6c, #f78989);
}

.status-icon.processing {
  background: linear-gradient(135deg, #409eff, #66b1ff);
}

.status-icon.accuracy {
  background: linear-gradient(135deg, #e6a23c, #ebb563);
}

.status-icon.throughput {
  background: linear-gradient(135deg, #909399, #a6a9ad);
}

.status-info {
  flex: 1;
}

.status-value {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 5px;
}

.status-label {
  font-size: 12px;
  color: #909399;
}

.chart-container {
  height: 200px;
  background: #f5f7fa;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.log-container {
  height: 200px;
  overflow-y: auto;
  background: #2d3748;
  border-radius: 4px;
  padding: 10px;
}

.log-entry {
  font-family: 'Courier New', monospace;
  font-size: 12px;
  margin-bottom: 5px;
  color: #e2e8f0;
}

.log-time {
  color: #a0aec0;
  margin-right: 10px;
}

.log-level {
  margin-right: 10px;
  font-weight: bold;
}

.log-entry.info .log-level {
  color: #48bb78;
}

.log-entry.warn .log-level {
  color: #ed8936;
}

.log-entry.error .log-level {
  color: #f56565;
}

.log-message {
  color: #e2e8f0;
}
</style> 