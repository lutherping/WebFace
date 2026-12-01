<template>
  <el-dialog 
    v-model="visible" 
    :title="`任务详情 - ${taskData?.name || ''}`" 
    width="900px"
    @close="handleClose"
  >
    <div class="task-details-container">
      <el-tabs v-model="activeTab">
        <el-tab-pane label="基本信息" name="info">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="任务ID">
              {{ taskData?.id }}
            </el-descriptions-item>
            <el-descriptions-item label="任务类型">
              <el-tag :type="getTaskTypeColor(taskData?.task_type)">
                {{ getTaskTypeText(taskData?.task_type) }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="getStatusColor(taskData?.status)">
                {{ getStatusText(taskData?.status) }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="优先级">
              <el-tag :type="getPriorityColor(taskData?.priority)">
                {{ getPriorityText(taskData?.priority) }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="创建时间">
              {{ formatDate(taskData?.created_at) }}
            </el-descriptions-item>
            <el-descriptions-item label="完成时间">
              {{ formatDate(taskData?.completed_at) }}
            </el-descriptions-item>
            <el-descriptions-item label="识别引擎">
              {{ taskData?.engine?.name || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="任务进度">
              <el-progress 
                :percentage="taskData?.progress || 0" 
                :color="getProgressColor(taskData?.status)"
              />
            </el-descriptions-item>
            <el-descriptions-item label="任务参数" :span="2">
              <pre class="code-block">{{ JSON.stringify(taskData?.params, null, 2) }}</pre>
            </el-descriptions-item>
            <el-descriptions-item label="数据源" :span="2">
              <pre class="code-block">{{ taskData?.data_source }}</pre>
            </el-descriptions-item>
          </el-descriptions>
        </el-tab-pane>

        <el-tab-pane label="识别结果" name="results">
          <div class="results-container">
            <el-table 
              :data="taskData?.results" 
              height="400" 
              v-loading="loadingResults"
            >
              <el-table-column type="index" label="#" width="50" />
              <el-table-column prop="input_data" label="输入数据" />
              <el-table-column prop="status" label="状态">
                <template #default="{ row }">
                  <el-tag :type="row.status === 'success' ? 'success' : 'danger'">
                    {{ row.status }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="output" label="输出结果" />
              <el-table-column prop="timestamp" label="时间">
                <template #default="{ row }">
                  {{ formatDate(row.timestamp) }}
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <el-tab-pane label="任务日志" name="logs">
          <div class="log-container">
            <div 
              v-for="(log, index) in taskData?.logs" 
              :key="index"
              class="log-entry"
              :class="log.level"
            >
              <span class="log-time">{{ formatDate(log.timestamp) }}</span>
              <span class="log-level">{{ log.level.toUpperCase() }}</span>
              <span class="log-message">{{ log.message }}</span>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <template #footer>
      <el-button @click="handleClose">关闭</el-button>
      <el-button @click="handleRefresh" :loading="refreshing">刷新</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, onMounted } from 'vue'
import {
  VideoPlay,
  Clock,
  SuccessFilled,
  CircleCloseFilled,
  Warning
} from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  taskData: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:modelValue', 'refresh'])

const visible = ref(false)
const activeTab = ref('info')
const loadingResults = ref(false)
const refreshing = ref(false)

const taskTypeMap = {
  face_recognition: { text: '人脸识别', color: 'primary' },
  face_comparison: { text: '人脸比对', color: 'success' },
  feature_extraction: { text: '特征提取', color: 'info' },
  batch_processing: { text: '批量处理', color: 'warning' }
}

const statusMap = {
  pending: { text: '等待中', color: 'info', icon: Clock },
  running: { text: '运行中', color: 'primary', icon: VideoPlay },
  completed: { text: '已完成', color: 'success', icon: SuccessFilled },
  failed: { text: '失败', color: 'danger', icon: CircleCloseFilled },
  cancelled: { text: '已取消', color: 'warning', icon: Warning }
}

const priorityMap = {
  low: { text: '低', color: 'info' },
  medium: { text: '中', color: 'primary' },
  high: { text: '高', color: 'danger' }
}

const getTaskTypeText = (type) => taskTypeMap[type]?.text || '未知'
const getTaskTypeColor = (type) => taskTypeMap[type]?.color || 'info'
const getStatusText = (status) => statusMap[status]?.text || '未知'
const getStatusColor = (status) => statusMap[status]?.color || 'info'
const getPriorityText = (p) => priorityMap[p]?.text || '未知'
const getPriorityColor = (p) => priorityMap[p]?.color || 'info'

const getProgressColor = (status) => {
  if (status === 'failed') return '#f56c6c'
  if (status === 'completed') return '#67c23a'
  return '#409eff'
}

const formatDate = (dateString) => {
  if (!dateString) return '-'
  return new Date(dateString).toLocaleString()
}

watch(() => props.modelValue, (val) => {
  visible.value = val
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const handleRefresh = async () => {
  refreshing.value = true
  try {
    emit('refresh', props.taskData.id)
  } finally {
    refreshing.value = false
  }
}

const handleClose = () => {
  visible.value = false
}
</script>

<style scoped>
.code-block {
  background-color: #f5f5f5;
  padding: 10px;
  border-radius: 4px;
  font-family: monospace;
  white-space: pre-wrap;
  word-break: break-all;
}

.log-container {
  height: 400px;
  overflow-y: auto;
  background-color: #2d3748;
  color: #e2e8f0;
  padding: 10px;
  border-radius: 4px;
}

.log-entry {
  font-family: 'Courier New', monospace;
  font-size: 13px;
  margin-bottom: 5px;
}

.log-time {
  color: #a0aec0;
  margin-right: 15px;
}

.log-level {
  font-weight: bold;
  margin-right: 15px;
}

.log-entry.info .log-level {
  color: #48bb78;
}

.log-entry.warning .log-level {
  color: #ed8936;
}

.log-entry.error .log-level {
  color: #f56565;
}
</style> 