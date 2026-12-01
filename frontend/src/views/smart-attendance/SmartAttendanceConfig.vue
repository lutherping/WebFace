<template>
  <div class="config-container">
    <!-- 配置列表 -->
    <div class="config-list">
      <div class="list-header">
        <h3>识别配置</h3>
        <el-button type="primary" @click="showCreateDialog = true" :icon="Plus">
          新建配置
        </el-button>
      </div>
      
      <el-table :data="configs" style="width: 100%">
        <el-table-column prop="name" label="配置名称" width="150" />
        <el-table-column prop="recognition_engine_display" label="识别引擎" width="120" />
        <el-table-column prop="confidence_threshold" label="置信度阈值" width="100">
          <template #default="scope">
            {{ (scope.row.confidence_threshold * 100).toFixed(0) }}%
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="80">
          <template #default="scope">
            <el-tag :type="scope.row.is_active ? 'success' : 'info'">
              {{ scope.row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="160">
          <template #default="scope">
            {{ formatTime(scope.row.updated_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="scope">
            <el-button 
              v-if="!scope.row.is_active"
              type="success" 
              size="small"
              @click="activateConfig(scope.row)"
            >
              启用
            </el-button>
            <el-button 
              type="primary" 
              size="small"
              @click="editConfig(scope.row)"
            >
              编辑
            </el-button>
            <el-button 
              type="danger" 
              size="small"
              @click="deleteConfig(scope.row)"
              :disabled="scope.row.is_active"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 配置详情 -->
    <div v-if="selectedConfig" class="config-detail">
      <el-card>
        <template #header>
          <div class="card-header">
            <span>配置详情: {{ selectedConfig.name }}</span>
            <el-button type="text" @click="selectedConfig = null">关闭</el-button>
          </div>
        </template>

        <el-form :model="selectedConfig" label-width="150px" readonly>
          <!-- 基本信息 -->
          <el-divider content-position="left">基本信息</el-divider>
          <el-form-item label="配置名称">
            <span>{{ selectedConfig.name }}</span>
          </el-form-item>
          <el-form-item label="描述">
            <span>{{ selectedConfig.description || '无' }}</span>
          </el-form-item>
          <el-form-item label="识别引擎">
            <span>{{ selectedConfig.recognition_engine_display }}</span>
          </el-form-item>

          <!-- 阈值配置 -->
          <el-divider content-position="left">阈值配置</el-divider>
          <el-form-item label="置信度阈值">
            <span>{{ (selectedConfig.confidence_threshold * 100).toFixed(0) }}%</span>
          </el-form-item>
          <el-form-item label="人脸检测阈值">
            <span>{{ (selectedConfig.face_detection_threshold * 100).toFixed(0) }}%</span>
          </el-form-item>

          <!-- 超时配置 -->
          <el-divider content-position="left">超时配置</el-divider>
          <el-form-item label="检测超时时间">
            <span>{{ selectedConfig.detection_timeout }} 秒</span>
          </el-form-item>
          <el-form-item label="处理超时时间">
            <span>{{ selectedConfig.processing_timeout }} 秒</span>
          </el-form-item>

          <!-- 性能配置 -->
          <el-divider content-position="left">性能配置</el-divider>
          <el-form-item label="每帧最大人脸数">
            <span>{{ selectedConfig.max_faces_per_frame }}</span>
          </el-form-item>
          <el-form-item label="跳帧数量">
            <span>{{ selectedConfig.frame_skip_count }}</span>
          </el-form-item>
          <el-form-item label="图像缩放因子">
            <span>{{ selectedConfig.resize_factor }}</span>
          </el-form-item>

          <!-- 高级配置 -->
          <el-divider content-position="left">高级配置</el-divider>
          <el-form-item label="启用人脸跟踪">
            <el-tag :type="selectedConfig.enable_face_tracking ? 'success' : 'info'">
              {{ selectedConfig.enable_face_tracking ? '是' : '否' }}
            </el-tag>
          </el-form-item>
          <el-form-item label="启用质量检查">
            <el-tag :type="selectedConfig.enable_quality_check ? 'success' : 'info'">
              {{ selectedConfig.enable_quality_check ? '是' : '否' }}
            </el-tag>
          </el-form-item>
          <el-form-item label="最小人脸尺寸">
            <span>{{ selectedConfig.min_face_size }} 像素</span>
          </el-form-item>
          <el-form-item label="重复检测窗口">
            <span>{{ selectedConfig.duplicate_detection_window }} 秒</span>
          </el-form-item>
        </el-form>
      </el-card>
    </div>

    <!-- 创建/编辑配置对话框 -->
    <el-dialog 
      v-model="showCreateDialog"
      :title="editingConfig ? '编辑配置' : '新建配置'"
      width="800px"
      @close="resetForm"
    >
      <el-form 
        ref="configFormRef"
        :model="configForm"
        :rules="configRules"
        label-width="150px"
      >
        <!-- 基本信息 -->
        <el-divider content-position="left">基本信息</el-divider>
        <el-form-item label="配置名称" prop="name">
          <el-input v-model="configForm.name" placeholder="请输入配置名称" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input 
            v-model="configForm.description" 
            type="textarea"
            :rows="2"
            placeholder="请输入配置描述"
          />
        </el-form-item>
        <el-form-item label="识别引擎" prop="recognition_engine">
          <el-select v-model="configForm.recognition_engine" style="width: 100%">
            <el-option label="face_recognition库" value="FACE_RECOGNITION" />
            <el-option label="OpenCV DNN" value="OPENCV_DNN" />
            <el-option label="dlib库" value="DLIB" />
            <el-option label="MTCNN" value="MTCNN" />
          </el-select>
        </el-form-item>

        <!-- 阈值配置 -->
        <el-divider content-position="left">阈值配置</el-divider>
        <el-form-item label="置信度阈值" prop="confidence_threshold">
          <el-slider 
            v-model="configForm.confidence_threshold"
            :min="0"
            :max="1"
            :step="0.01"
            show-input
            :format-tooltip="(val) => `${(val * 100).toFixed(0)}%`"
          />
          <div class="form-tip">识别结果的最低置信度要求，建议设置为60%-80%</div>
        </el-form-item>
        <el-form-item label="人脸检测阈值" prop="face_detection_threshold">
          <el-slider 
            v-model="configForm.face_detection_threshold"
            :min="0"
            :max="1"
            :step="0.01"
            show-input
            :format-tooltip="(val) => `${(val * 100).toFixed(0)}%`"
          />
          <div class="form-tip">人脸检测的最低置信度要求</div>
        </el-form-item>

        <!-- 超时配置 -->
        <el-divider content-position="left">超时配置</el-divider>
        <el-form-item label="检测超时时间" prop="detection_timeout">
          <el-input-number 
            v-model="configForm.detection_timeout"
            :min="5"
            :max="120"
            controls-position="right"
          />
          <span style="margin-left: 10px">秒</span>
        </el-form-item>
        <el-form-item label="处理超时时间" prop="processing_timeout">
          <el-input-number 
            v-model="configForm.processing_timeout"
            :min="1"
            :max="60"
            controls-position="right"
          />
          <span style="margin-left: 10px">秒</span>
        </el-form-item>

        <!-- 性能配置 -->
        <el-divider content-position="left">性能配置</el-divider>
        <el-form-item label="每帧最大人脸数" prop="max_faces_per_frame">
          <el-input-number 
            v-model="configForm.max_faces_per_frame"
            :min="1"
            :max="50"
            controls-position="right"
          />
          <div class="form-tip">限制每帧处理的最大人脸数量，提高性能</div>
        </el-form-item>
        <el-form-item label="跳帧数量" prop="frame_skip_count">
          <el-input-number 
            v-model="configForm.frame_skip_count"
            :min="1"
            :max="10"
            controls-position="right"
          />
          <div class="form-tip">每隔几帧处理一次，减少计算量</div>
        </el-form-item>
        <el-form-item label="图像缩放因子" prop="resize_factor">
          <el-slider 
            v-model="configForm.resize_factor"
            :min="0.1"
            :max="2.0"
            :step="0.1"
            show-input
          />
          <div class="form-tip">图像缩放比例，小于1可提高处理速度</div>
        </el-form-item>

        <!-- 高级配置 -->
        <el-divider content-position="left">高级配置</el-divider>
        <el-form-item label="启用人脸跟踪">
          <el-switch v-model="configForm.enable_face_tracking" />
          <div class="form-tip">跟踪已检测的人脸，提高识别稳定性</div>
        </el-form-item>
        <el-form-item label="启用质量检查">
          <el-switch v-model="configForm.enable_quality_check" />
          <div class="form-tip">检查人脸图像质量，过滤模糊或角度不佳的人脸</div>
        </el-form-item>
        <el-form-item label="最小人脸尺寸" prop="min_face_size">
          <el-input-number 
            v-model="configForm.min_face_size"
            :min="20"
            :max="200"
            controls-position="right"
          />
          <span style="margin-left: 10px">像素</span>
          <div class="form-tip">小于此尺寸的人脸将被忽略</div>
        </el-form-item>
        <el-form-item label="重复检测窗口" prop="duplicate_detection_window">
          <el-input-number 
            v-model="configForm.duplicate_detection_window"
            :min="1"
            :max="60"
            controls-position="right"
          />
          <span style="margin-left: 10px">秒</span>
          <div class="form-tip">在此时间窗口内，同一人员不会重复记录</div>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="saveConfig"
          :loading="loading"
        >
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

// 定义事件
const emit = defineEmits(['config-updated'])

// 响应式数据
const loading = ref(false)
const configs = ref([])
const selectedConfig = ref(null)
const showCreateDialog = ref(false)
const editingConfig = ref(null)

// 表单数据
const configForm = reactive({
  name: '',
  description: '',
  recognition_engine: 'FACE_RECOGNITION',
  confidence_threshold: 0.6,
  face_detection_threshold: 0.5,
  detection_timeout: 30,
  processing_timeout: 10,
  max_faces_per_frame: 10,
  frame_skip_count: 1,
  resize_factor: 0.5,
  enable_face_tracking: true,
  enable_quality_check: true,
  min_face_size: 50,
  duplicate_detection_window: 5
})

const configRules = {
  name: [
    { required: true, message: '请输入配置名称', trigger: 'blur' }
  ],
  recognition_engine: [
    { required: true, message: '请选择识别引擎', trigger: 'change' }
  ],
  confidence_threshold: [
    { required: true, message: '请设置置信度阈值', trigger: 'blur' }
  ]
}

const configFormRef = ref(null)

// 方法
const loadConfigs = async () => {
  try {
    const response = await fetch('/api/v1/smart-attendance/api/configs/')
    if (response.ok) {
      const data = await response.json()
      configs.value = data.results || []
    }
  } catch (error) {
    console.error('加载配置失败:', error)
    ElMessage.error('加载配置失败')
  }
}

const activateConfig = async (config) => {
  try {
    loading.value = true
    const response = await fetch(`/api/v1/smart-attendance/api/configs/${config.id}/activate/`, {
      method: 'POST'
    })
    
    if (response.ok) {
      ElMessage.success(`配置 ${config.name} 已激活`)
      await loadConfigs()
      emit('config-updated')
    } else {
      const error = await response.json()
      ElMessage.error(error.message || '激活配置失败')
    }
  } catch (error) {
    console.error('激活配置失败:', error)
    ElMessage.error('激活配置失败')
  } finally {
    loading.value = false
  }
}

const editConfig = (config) => {
  editingConfig.value = config
  Object.assign(configForm, config)
  showCreateDialog.value = true
}

const deleteConfig = async (config) => {
  try {
    await ElMessageBox.confirm(`确定要删除配置 "${config.name}" 吗？`, '确认删除', {
      type: 'warning'
    })
    
    const response = await fetch(`/api/v1/smart-attendance/api/configs/${config.id}/`, {
      method: 'DELETE'
    })
    
    if (response.ok) {
      ElMessage.success('配置删除成功')
      await loadConfigs()
    } else {
      ElMessage.error('删除配置失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除配置失败:', error)
      ElMessage.error('删除配置失败')
    }
  }
}

const saveConfig = async () => {
  if (!configFormRef.value) return
  
  try {
    await configFormRef.value.validate()
    loading.value = true
    
    const url = editingConfig.value 
      ? `/api/v1/smart-attendance/api/configs/${editingConfig.value.id}/`
      : '/api/v1/smart-attendance/api/configs/'
    
    const method = editingConfig.value ? 'PUT' : 'POST'
    
    const response = await fetch(url, {
      method,
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(configForm)
    })
    
    if (response.ok) {
      ElMessage.success(editingConfig.value ? '配置更新成功' : '配置创建成功')
      showCreateDialog.value = false
      await loadConfigs()
      emit('config-updated')
    } else {
      const error = await response.json()
      ElMessage.error(error.message || '保存配置失败')
    }
  } catch (error) {
    console.error('保存配置失败:', error)
    ElMessage.error('保存配置失败')
  } finally {
    loading.value = false
  }
}

const resetForm = () => {
  editingConfig.value = null
  Object.assign(configForm, {
    name: '',
    description: '',
    recognition_engine: 'FACE_RECOGNITION',
    confidence_threshold: 0.6,
    face_detection_threshold: 0.5,
    detection_timeout: 30,
    processing_timeout: 10,
    max_faces_per_frame: 10,
    frame_skip_count: 1,
    resize_factor: 0.5,
    enable_face_tracking: true,
    enable_quality_check: true,
    min_face_size: 50,
    duplicate_detection_window: 5
  })
}

const formatTime = (timeStr) => {
  return new Date(timeStr).toLocaleString('zh-CN')
}

// 生命周期
onMounted(() => {
  loadConfigs()
})
</script>
