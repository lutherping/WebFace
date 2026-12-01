<template>
  <el-dialog
    :model-value="modelValue"
    title="人脸管理"
    width="800px"
    :before-close="handleClose"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="face-manage-container">
      <!-- 人员信息 -->
      <el-card class="person-info" shadow="never">
        <div class="person-header">
          <el-avatar
            :size="60"
            :src="personData?.avatar_url || '/static/images/default-avatar.svg'"
          >
            <el-icon v-if="!personData?.avatar_url"><User /></el-icon>
          </el-avatar>
          <div class="person-details">
            <h3>{{ personData?.name }}</h3>
            <p>囚号：{{ personData?.prisoner_number }}</p>
            <p>身份证：{{ personData?.id_card }}</p>
            <el-tag :type="getStatusColor(personData?.status)">
              {{ getStatusText(personData?.status) }}
            </el-tag>
          </div>
        </div>
      </el-card>

      <!-- 人脸操作区 -->
      <el-card class="face-actions" shadow="never">
        <div class="actions-header">
          <h4>人脸识别管理</h4>
          <div class="action-buttons">
            <el-button 
              type="primary" 
              icon="Camera" 
              @click="openCameraCapture"
              :disabled="capturing"
            >
              {{ capturing ? '正在采集...' : '摄像头采集' }}
            </el-button>
            <el-button icon="Upload" @click="openFileUpload">
              上传照片
            </el-button>
            <el-button 
              v-if="selectedFaces.length > 0"
              type="danger" 
              icon="Delete" 
              @click="handleBatchDelete"
            >
              批量删除
            </el-button>
          </div>
        </div>

        <!-- 摄像头区域 -->
        <div v-if="showCamera" class="camera-section">
          <div class="camera-container">
            <video 
              ref="videoRef" 
              autoplay 
              muted 
              playsinline
              class="camera-video"
            ></video>
            <canvas 
              ref="canvasRef" 
              class="capture-canvas"
              style="display: none;"
            ></canvas>
          </div>
          
          <div class="camera-controls">
            <el-button @click="closeCameraCapture">
              关闭摄像头
            </el-button>
            <el-button 
              type="primary" 
              @click="capturePhoto"
              :disabled="!cameraReady"
            >
              拍照采集
            </el-button>
            <el-button 
              type="success" 
              @click="startAutoCapture"
              :disabled="autoCapturing"
            >
              {{ autoCapturing ? '自动采集中...' : '开始自动采集' }}
            </el-button>
            <el-button 
              v-if="autoCapturing"
              type="warning" 
              @click="stopAutoCapture"
            >
              停止自动采集
            </el-button>
          </div>

          <!-- 实时检测结果 -->
          <div v-if="detectResult" class="detect-result">
            <el-alert
              :title="`检测到 ${detectResult.faces?.length || 0} 张人脸`"
              :type="detectResult.faces?.length > 0 ? 'success' : 'warning'"
              :closable="false"
            />
          </div>
        </div>

        <!-- 文件上传 -->
        <input
          ref="fileInputRef"
          type="file"
          accept="image/*"
          multiple
          style="display: none;"
          @change="handleFileInputChange"
        />
      </el-card>

      <!-- 人脸列表 -->
      <el-card class="face-list" shadow="never">
        <div class="list-header">
          <h4>已采集人脸 ({{ faceList.length }})</h4>
          <div class="list-actions">
            <el-button-group>
              <el-button 
                :type="viewMode === 'grid' ? 'primary' : ''"
                icon="Grid"
                @click="viewMode = 'grid'"
              >
                网格视图
              </el-button>
              <el-button 
                :type="viewMode === 'list' ? 'primary' : ''"
                icon="List"
                @click="viewMode = 'list'"
              >
                列表视图
              </el-button>
            </el-button-group>
          </div>
        </div>

        <!-- 网格视图 -->
        <div v-if="viewMode === 'grid'" class="face-grid">
          <div 
            v-for="face in faceList" 
            :key="face.id"
            class="face-item"
            :class="{ selected: selectedFaces.includes(face.id) }"
            @click="toggleSelectFace(face.id)"
          >
            <div class="face-image">
              <img :src="face.image_url" :alt="`人脸${face.id}`" />
              <div class="face-overlay">
                <el-button-group>
                  <el-button size="small" icon="View" @click.stop="previewFace(face)">
                    预览
                  </el-button>
                  <el-button 
                    size="small" 
                    type="danger" 
                    icon="Delete" 
                    @click.stop="deleteFace(face)"
                  >
                    删除
                  </el-button>
                </el-button-group>
              </div>
            </div>
            
            <div class="face-info">
              <p class="face-quality">
                质量: 
                <el-tag 
                  :type="getQualityColor(face.quality_score)"
                  size="small"
                >
                  {{ getQualityText(face.quality_score) }}
                </el-tag>
              </p>
              <p class="face-time">{{ formatDate(face.created_at) }}</p>
            </div>

            <!-- 选择框 -->
            <el-checkbox 
              :model-value="selectedFaces.includes(face.id)"
              @change="toggleSelectFace(face.id)"
              class="face-checkbox"
              @click.stop
            />
          </div>
        </div>

        <!-- 列表视图 -->
        <el-table 
          v-if="viewMode === 'list'"
          :data="faceList" 
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="55" />
          <el-table-column type="index" label="序号" width="60" />
          
          <el-table-column label="人脸图片" width="100">
            <template #default="{ row }">
              <img 
                :src="row.image_url" 
                class="face-thumbnail"
                @click="previewFace(row)"
              />
            </template>
          </el-table-column>

          <el-table-column label="质量评分" width="120">
            <template #default="{ row }">
              <el-progress
                :percentage="Math.round(row.quality_score * 100)"
                :color="getProgressColor(row.quality_score)"
                :stroke-width="8"
              />
            </template>
          </el-table-column>

          <el-table-column label="特征向量" width="100">
            <template #default="{ row }">
              <el-tag v-if="row.face_encoding" type="success" size="small">
                已提取
              </el-tag>
              <el-tag v-else type="warning" size="small">
                未提取
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="created_at" label="采集时间" width="160">
            <template #default="{ row }">
              {{ formatDate(row.created_at) }}
            </template>
          </el-table-column>

          <el-table-column label="操作" width="150">
            <template #default="{ row }">
              <el-button-group>
                <el-button size="small" icon="View" @click="previewFace(row)">
                  预览
                </el-button>
                <el-button 
                  size="small" 
                  type="danger" 
                  icon="Delete" 
                  @click="deleteFace(row)"
                >
                  删除
                </el-button>
              </el-button-group>
            </template>
          </el-table-column>
        </el-table>

        <!-- 空状态 -->
        <el-empty v-if="faceList.length === 0" description="暂无人脸数据">
          <el-button type="primary" @click="openCameraCapture">
            开始采集人脸
          </el-button>
        </el-empty>
      </el-card>
    </div>

    <!-- 人脸预览对话框 -->
    <el-dialog
      v-model="previewVisible"
      title="人脸预览"
      width="400px"
      append-to-body
    >
      <div v-if="currentPreviewFace" class="face-preview">
        <img :src="currentPreviewFace.image_url" class="preview-image" />
        <el-descriptions :column="1">
          <el-descriptions-item label="质量评分">
            {{ (currentPreviewFace.quality_score * 100).toFixed(1) }}%
          </el-descriptions-item>
          <el-descriptions-item label="采集时间">
            {{ formatDate(currentPreviewFace.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="特征状态">
            <el-tag v-if="currentPreviewFace.face_encoding" type="success">
              已提取特征
            </el-tag>
            <el-tag v-else type="warning">
              未提取特征
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button type="primary" @click="handleSubmit">
          保存设置
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, computed, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { User } from '@element-plus/icons-vue'

// 组件属性
const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  personData: {
    type: Object,
    default: null
  }
})

// 组件事件
const emit = defineEmits(['update:modelValue', 'success'])

// 响应式数据
const videoRef = ref()
const canvasRef = ref()
const fileInputRef = ref()
const capturing = ref(false)
const showCamera = ref(false)
const cameraReady = ref(false)
const autoCapturing = ref(false)
const viewMode = ref('grid')
const previewVisible = ref(false)
const currentPreviewFace = ref(null)
const detectResult = ref(null)
const selectedFaces = ref([])

// 人脸列表
const faceList = ref([])

// 自动采集定时器
let autoCaptureTimer = null
let mediaStream = null

// 人员类型映射
const personTypeMap = {
  prisoner: { text: '在押人员', color: 'danger' },
  guard: { text: '管教人员', color: 'warning' },
  staff: { text: '工作人员', color: 'success' },
  visitor: { text: '访客', color: 'info' }
}

// 状态映射
const statusMap = {
  ACTIVE: { text: '在监', color: 'success' },
  RELEASED: { text: '释放', color: 'info' },
  TRANSFERRED: { text: '转移', color: 'warning' },
  SUSPENDED: { text: '暂停', color: 'danger' }
}

// 计算属性

// 方法
const getPersonTypeText = (type) => personTypeMap[type]?.text || '未知'
const getPersonTypeColor = (type) => personTypeMap[type]?.color || 'info'

const getStatusText = (status) => statusMap[status]?.text || '未知'
const getStatusColor = (status) => statusMap[status]?.color || 'info'

const getQualityText = (score) => {
  if (score >= 0.8) return '优秀'
  if (score >= 0.6) return '良好'
  if (score >= 0.4) return '一般'
  return '较差'
}

const getQualityColor = (score) => {
  if (score >= 0.8) return 'success'
  if (score >= 0.6) return 'primary'
  if (score >= 0.4) return 'warning'
  return 'danger'
}

const getProgressColor = (score) => {
  if (score >= 0.8) return '#67c23a'
  if (score >= 0.6) return '#409eff'
  if (score >= 0.4) return '#e6a23c'
  return '#f56c6c'
}

const formatDate = (dateString) => {
  if (!dateString) return '-'
  return new Date(dateString).toLocaleString('zh-CN')
}

const getCsrfToken = () => {
  const cookies = document.cookie.split(';')
  for (let cookie of cookies) {
    const [name, value] = cookie.trim().split('=')
    if (name === 'csrftoken') {
      return value
    }
  }
  return ''
}

// 加载人脸列表
const loadFaceList = async () => {
  if (!props.personData?.id) return

  try {
    const response = await fetch(`/api/v1/faces/persons/${props.personData.id}/face-data/`)
    if (response.ok) {
      const data = await response.json()
      faceList.value = data.faces || data.results || data || []
    } else {
      throw new Error('Failed to load faces')
    }
  } catch (error) {
    ElMessage.error('加载人脸列表失败')
    console.error('Load face list error:', error)
  }
}

// 打开摄像头
const openCameraCapture = async () => {
  try {
    capturing.value = true
    showCamera.value = true
    
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { 
        width: { ideal: 640 },
        height: { ideal: 480 },
        facingMode: 'user'
      }
    })
    
    mediaStream = stream
    videoRef.value.srcObject = stream
    
    videoRef.value.onloadedmetadata = () => {
      cameraReady.value = true
      capturing.value = false
      ElMessage.success('摄像头已启动')
      
      // 开始实时人脸检测
      startRealTimeDetection()
    }
  } catch (error) {
    capturing.value = false
    showCamera.value = false
    ElMessage.error('无法访问摄像头')
    console.error('Camera error:', error)
  }
}

// 关闭摄像头
const closeCameraCapture = () => {
  if (mediaStream) {
    mediaStream.getTracks().forEach(track => track.stop())
    mediaStream = null
  }
  
  showCamera.value = false
  cameraReady.value = false
  capturing.value = false
  stopAutoCapture()
  detectResult.value = null
}

// 实时人脸检测
const startRealTimeDetection = () => {
  const detectInterval = setInterval(async () => {
    if (!cameraReady.value || !videoRef.value) {
      clearInterval(detectInterval)
      return
    }

    try {
      const canvas = canvasRef.value
      const video = videoRef.value
      const context = canvas.getContext('2d')
      
      canvas.width = video.videoWidth
      canvas.height = video.videoHeight
      context.drawImage(video, 0, 0)
      
      const imageData = canvas.toDataURL('image/jpeg', 0.8)
      
      // 调用人脸检测API
      const response = await fetch('/api/v1/faces/detect/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken()
        },
        body: JSON.stringify({ image: imageData })
      })
      
      if (response.ok) {
        const result = await response.json()
        detectResult.value = result
      }
    } catch (error) {
      console.error('Real-time detection error:', error)
    }
  }, 1000) // 每秒检测一次
}

// 拍照采集
const capturePhoto = async () => {
  if (!cameraReady.value) return

  try {
    const canvas = canvasRef.value
    const video = videoRef.value
    const context = canvas.getContext('2d')
    
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    context.drawImage(video, 0, 0)
    
    const imageData = canvas.toDataURL('image/jpeg', 0.8)
    
    await uploadFaceImage(imageData)
  } catch (error) {
    ElMessage.error('拍照失败')
    console.error('Capture error:', error)
  }
}

// 开始自动采集
const startAutoCapture = () => {
  autoCapturing.value = true
  
  autoCaptureTimer = setInterval(async () => {
    if (detectResult.value?.faces?.length > 0) {
      await capturePhoto()
    }
  }, 3000) // 每3秒自动拍照一次（当检测到人脸时）
  
  ElMessage.success('自动采集已开始')
}

// 停止自动采集
const stopAutoCapture = () => {
  autoCapturing.value = false
  
  if (autoCaptureTimer) {
    clearInterval(autoCaptureTimer)
    autoCaptureTimer = null
  }
  
  ElMessage.info('自动采集已停止')
}

// 上传人脸图片
const uploadFaceImage = async (imageData) => {
  try {
    const response = await fetch('/api/v1/faces/upload/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCsrfToken()
      },
      body: JSON.stringify({
        person_id: props.personData.id,
        image: imageData
      })
    })

    if (response.ok) {
      const result = await response.json()
      ElMessage.success('人脸采集成功')
      loadFaceList()
    } else {
      const error = await response.json()
      throw new Error(error.message || '上传失败')
    }
  } catch (error) {
    ElMessage.error(error.message || '人脸采集失败')
    console.error('Upload face error:', error)
  }
}

// 打开文件上传
const openFileUpload = () => {
  fileInputRef.value.click()
}

// 处理文件输入变化
const handleFileInputChange = (event) => {
  const files = event.target.files
  if (files && files.length > 0) {
    Array.from(files).forEach(file => {
      handleFileUpload(file)
    })
    // 清空input，允许重复选择同一文件
    event.target.value = ''
  }
}

// 处理文件上传
const handleFileUpload = async (file) => {
  try {
    // 验证文件类型和大小
    if (!file.type.startsWith('image/')) {
      ElMessage.error('只能上传图片文件!')
      return
    }
    if (file.size / 1024 / 1024 > 5) {
      ElMessage.error('图片大小不能超过 5MB!')
      return
    }

    const reader = new FileReader()
    reader.onload = async (e) => {
      const imageData = e.target.result
      await uploadFaceImage(imageData)
    }
    reader.readAsDataURL(file)
  } catch (error) {
    ElMessage.error('文件读取失败')
    console.error('File upload error:', error)
  }
}



// 切换选择人脸
const toggleSelectFace = (faceId) => {
  const index = selectedFaces.value.indexOf(faceId)
  if (index > -1) {
    selectedFaces.value.splice(index, 1)
  } else {
    selectedFaces.value.push(faceId)
  }
}

// 表格选择变化
const handleSelectionChange = (selection) => {
  selectedFaces.value = selection.map(item => item.id)
}

// 预览人脸
const previewFace = (face) => {
  currentPreviewFace.value = face
  previewVisible.value = true
}

// 删除单个人脸
const deleteFace = async (face) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除这张人脸图片吗？',
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const response = await fetch(`/api/v1/faces/face-data/${face.id}/`, {
      method: 'DELETE',
      headers: {
        'X-CSRFToken': getCsrfToken()
      }
    })

    if (response.ok) {
      ElMessage.success('删除成功')
      loadFaceList()
    } else {
      throw new Error('删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
      console.error('Delete face error:', error)
    }
  }
}

// 批量删除人脸
const handleBatchDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedFaces.value.length} 张人脸图片吗？`,
      '批量删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const promises = selectedFaces.value.map(faceId =>
      fetch(`/api/v1/faces/face-data/${faceId}/`, {
        method: 'DELETE',
        headers: {
          'X-CSRFToken': getCsrfToken()
        }
      })
    )

    await Promise.all(promises)
    ElMessage.success('批量删除成功')
    selectedFaces.value = []
    loadFaceList()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
      console.error('Batch delete error:', error)
    }
  }
}

// 关闭对话框
const handleClose = () => {
  closeCameraCapture()
  emit('update:modelValue', false)
}

// 提交
const handleSubmit = () => {
  emit('success')
  handleClose()
}

// 监听对话框显示状态
watch(() => props.modelValue, (visible) => {
  if (visible && props.personData) {
    loadFaceList()
  } else {
    closeCameraCapture()
  }
})

// 组件卸载时清理资源
onUnmounted(() => {
  closeCameraCapture()
})
</script>

<style lang="scss" scoped>
.face-manage-container {
  .person-info {
    margin-bottom: 20px;

    .person-header {
      display: flex;
      align-items: center;
      gap: 16px;

      .person-details {
        h3 {
          margin: 0 0 8px;
          font-size: 18px;
        }

        p {
          margin: 0 0 8px;
          color: #666;
          font-size: 14px;
        }
      }
    }
  }

  .face-actions {
    margin-bottom: 20px;

    .actions-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;

      h4 {
        margin: 0;
      }

      .action-buttons {
        display: flex;
        gap: 8px;
      }
    }

    .camera-section {
      .camera-container {
        text-align: center;
        margin-bottom: 16px;

        .camera-video {
          width: 100%;
          max-width: 640px;
          height: auto;
          border-radius: 8px;
          border: 2px solid #ddd;
        }
      }

      .camera-controls {
        display: flex;
        justify-content: center;
        gap: 12px;
        margin-bottom: 16px;
      }

      .detect-result {
        margin-top: 16px;
      }
    }
  }

  .face-list {
    .list-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;

      h4 {
        margin: 0;
      }
    }

    .face-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
      gap: 16px;

      .face-item {
        position: relative;
        border: 2px solid transparent;
        border-radius: 8px;
        overflow: hidden;
        cursor: pointer;
        transition: all 0.3s ease;

        &:hover {
          border-color: #409eff;
          transform: translateY(-2px);
        }

        &.selected {
          border-color: #409eff;
          background-color: #f0f8ff;
        }

        .face-image {
          position: relative;
          width: 100%;
          height: 150px;
          overflow: hidden;

          img {
            width: 100%;
            height: 100%;
            object-fit: cover;
          }

          .face-overlay {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.7);
            display: flex;
            justify-content: center;
            align-items: center;
            opacity: 0;
            transition: opacity 0.3s ease;
          }

          &:hover .face-overlay {
            opacity: 1;
          }
        }

        .face-info {
          padding: 12px;

          p {
            margin: 0 0 4px;
            font-size: 12px;
            color: #666;
          }
        }

        .face-checkbox {
          position: absolute;
          top: 8px;
          right: 8px;
          background: rgba(255, 255, 255, 0.9);
          border-radius: 4px;
          padding: 2px;
        }
      }
    }

    .face-thumbnail {
      width: 60px;
      height: 60px;
      object-fit: cover;
      border-radius: 4px;
      cursor: pointer;
    }
  }
}

.face-preview {
  text-align: center;

  .preview-image {
    width: 100%;
    max-width: 300px;
    border-radius: 8px;
    margin-bottom: 16px;
  }
}

.dialog-footer {
  text-align: right;
}
</style>