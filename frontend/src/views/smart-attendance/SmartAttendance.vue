<template>
  <div class="smart-attendance-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><VideoCamera /></el-icon>
        智能点名系统
      </h1>
      <p class="page-description">基于LangGraph框架的AI智能点名系统</p>
    </div>

    <!-- 主要内容区域 -->
    <div class="main-content">
      <!-- 左侧摄像头选择和预览 -->
      <div class="camera-section">
        <el-card class="camera-card">
          <template #header>
            <div class="card-header">
              <span>摄像头选择</span>
              <el-button
                type="primary"
                size="small"
                @click="refreshCameras"
                :loading="loading"
                :icon="Refresh"
              >
                刷新
              </el-button>
            </div>
          </template>

          <!-- 摄像头选择 -->
          <div class="camera-selector">
            <el-select
              v-model="selectedCameraId"
              placeholder="请选择已启用的摄像头"
              @change="onCameraChange"
              style="width: 100%"
            >
              <el-option
                v-for="camera in availableCameras"
                :key="camera.id"
                :label="camera.name"
                :value="camera.id"
                :disabled="false"
              >
                <span>{{ camera.name }}</span>
                <el-tag
                  type="success"
                  size="small"
                  style="margin-left: 10px"
                >
                  已启用
                </el-tag>
              </el-option>
            </el-select>

            <!-- 没有可用摄像头时的提示 -->
            <div v-if="availableCameras.length === 0" class="no-cameras-tip">
              <el-alert
                title="暂无可用摄像头"
                type="warning"
                :closable="false"
                show-icon
              >
                <template #default>
                  <p>当前没有已启用的摄像头，请先到 <router-link to="/cameras" style="color: #409EFF;">设备管理</router-link> 页面启用摄像头设备。</p>
                </template>
              </el-alert>
            </div>
          </div>

          <!-- 摄像头预览 -->
          <div class="camera-preview" v-if="selectedCameraId">
            <div class="preview-container">
              <img
                v-if="currentFrame"
                :src="currentFrame"
                alt="摄像头预览"
                class="preview-image"
              />
              <div v-else class="preview-loading">
                <el-icon class="is-loading"><Loading /></el-icon>
                <p>正在获取画面...</p>
              </div>
            </div>
          </div>

          <!-- 控制按钮 -->
          <div class="camera-controls" v-if="selectedCameraId">
            <el-button
              :type="isRecognizing ? 'danger' : 'primary'"
              @click="toggleRecognition"
              :loading="loading"
            >
              <template #icon>
                <el-icon>
                  <VideoPlay v-if="!isRecognizing" />
                  <VideoPause v-else />
                </el-icon>
              </template>
              {{ isRecognizing ? '停止识别' : '开始识别' }}
            </el-button>
          </div>
        </el-card>
      </div>

      <!-- 右侧AI对话界面 -->
      <div class="chat-section">
        <el-card class="chat-card">
          <template #header>
            <div class="card-header">
              <span>AI智能助手</span>
              <el-button
                type="info"
                size="small"
                @click="clearChat"
                :icon="Refresh"
              >
                清空对话
              </el-button>
            </div>
          </template>

          <!-- 对话历史 -->
          <div class="chat-history" ref="chatHistoryRef">
            <div
              v-for="(message, index) in chatMessages"
              :key="index"
              :class="['message', message.type]"
            >
              <div class="message-avatar">
                <el-icon v-if="message.type === 'user'"><User /></el-icon>
                <el-icon v-else><Setting /></el-icon>
              </div>
              <div class="message-content">
                <div class="message-text">{{ message.content }}</div>

                <!-- AI推理过程展示 -->
                <div v-if="message.type === 'ai' && message.reasoning" class="ai-reasoning">
                  <el-collapse>
                    <el-collapse-item title="🧠 AI推理过程" name="reasoning">
                      <div class="reasoning-content">{{ message.reasoning }}</div>
                    </el-collapse-item>
                  </el-collapse>
                </div>

                <!-- AI规划的操作 -->
                <div v-if="message.type === 'ai' && message.actions && message.actions.length > 0" class="ai-actions">
                  <div class="actions-title">🎯 规划操作:</div>
                  <div v-for="(action, index) in message.actions" :key="index" class="action-item">
                    <el-tag type="info" size="small">{{ action.action }}</el-tag>
                    <span class="action-desc">{{ action.description }}</span>
                  </div>
                </div>

                <div class="message-time">
                  {{ formatTime(message.timestamp) }}
                  <span v-if="message.model" class="model-info">· {{ message.model }}</span>
                </div>
              </div>
            </div>

            <div v-if="isAiThinking" class="message ai">
              <div class="message-avatar">
                <el-icon><Setting /></el-icon>
              </div>
              <div class="message-content">
                <div class="message-text">
                  <el-icon class="is-loading"><Loading /></el-icon>
                  AI正在思考...
                </div>
              </div>
            </div>
          </div>

          <!-- 输入框 -->
          <div class="chat-input">
            <el-input
              v-model="currentMessage"
              type="textarea"
              :rows="3"
              placeholder="请输入您的指令，例如：开始点名、统计出勤情况、查看识别结果等..."
              @keydown.ctrl.enter="sendMessage"
            />
            <div class="input-actions">
              <span class="input-tip">Ctrl + Enter 发送</span>
              <el-button
                type="primary"
                @click="sendMessage"
                :loading="isAiThinking"
                :disabled="!currentMessage.trim()"
              >
                发送
              </el-button>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 摄像头监控区域 -->
    <div v-if="currentSession && currentSession.status === 'ACTIVE'" class="camera-grid">
      <div 
        v-for="camera in activeCameras" 
        :key="camera.id"
        class="camera-item"
      >
        <el-card class="camera-card">
          <template #header>
            <div class="camera-header">
              <span>{{ camera.name }}</span>
              <el-tag 
                :type="camera.status === 'ONLINE' ? 'success' : 'danger'"
                size="small"
              >
                {{ camera.status }}
              </el-tag>
            </div>
          </template>

          <!-- 摄像头预览 -->
          <div class="camera-preview">
            <div v-if="camera.status === 'ONLINE'" class="preview-container">
              <img
                v-if="currentFrame && selectedCameraId === camera.id"
                :src="currentFrame"
                :alt="camera.name"
                class="preview-image"
              />
              <div v-else class="preview-loading">
                <el-icon class="is-loading"><Loading /></el-icon>
                <p>正在获取实时画面...</p>
              </div>
              
              <!-- 人脸检测框 -->
              <div 
                v-for="face in detectedFaces[camera.id] || []"
                :key="face.id"
                class="face-box"
                :style="getFaceBoxStyle(face.location)"
              >
                <div class="face-info">
                  <span v-if="face.person_name">{{ face.person_name }}</span>
                  <span class="confidence">{{ (face.confidence * 100).toFixed(1) }}%</span>
                </div>
              </div>
            </div>
            
            <div v-else class="preview-offline">
              <el-icon><VideoCamera /></el-icon>
              <p>摄像头离线</p>
            </div>
          </div>

          <!-- 摄像头统计 -->
          <div class="camera-stats">
            <div class="stat-row">
              <span>今日检测: {{ getCameraStats(camera.id).detections }}</span>
              <span>识别人数: {{ getCameraStats(camera.id).persons }}</span>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 实时考勤记录 -->
    <div v-if="currentSession" class="attendance-records">
      <el-card>
        <template #header>
          <div class="card-header">
            <span>实时考勤记录</span>
            <el-button 
              type="text" 
              @click="refreshRecords"
              :icon="Refresh"
            >
              刷新
            </el-button>
          </div>
        </template>

        <el-table 
          :data="recentRecords" 
          style="width: 100%"
          :max-height="300"
        >
          <el-table-column prop="detected_at" label="时间" width="180">
            <template #default="scope">
              {{ formatTime(scope.row.detected_at) }}
            </template>
          </el-table-column>
          <el-table-column prop="person_name" label="姓名" width="120" />
          <el-table-column prop="person_number" label="编号" width="120" />
          <el-table-column prop="camera_name" label="摄像头" width="150" />
          <el-table-column prop="confidence_score" label="置信度" width="100">
            <template #default="scope">
              <el-tag 
                :type="getConfidenceType(scope.row.confidence_level)"
                size="small"
              >
                {{ (scope.row.confidence_score * 100).toFixed(1) }}%
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template #default="scope">
              <el-button 
                type="text" 
                size="small"
                @click="viewRecord(scope.row)"
              >
                查看详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <!-- 创建会话对话框 -->
    <el-dialog 
      v-model="showCreateSessionDialog"
      title="创建考勤会话"
      width="600px"
    >
      <el-form 
        ref="sessionFormRef"
        :model="sessionForm"
        :rules="sessionRules"
        label-width="100px"
      >
        <el-form-item label="会话名称" prop="name">
          <el-input v-model="sessionForm.name" placeholder="请输入会话名称" />
        </el-form-item>
        <el-form-item label="会话描述" prop="description">
          <el-input 
            v-model="sessionForm.description" 
            type="textarea"
            :rows="3"
            placeholder="请输入会话描述"
          />
        </el-form-item>
        <el-form-item label="选择摄像头" prop="camera_ids">
          <el-select 
            v-model="sessionForm.camera_ids"
            multiple
            placeholder="请选择摄像头"
            style="width: 100%"
          >
            <el-option
              v-for="camera in availableCameras"
              :key="camera.id"
              :label="`${camera.name} (${camera.device_type_display})`"
              :value="camera.id"
              :disabled="camera.status !== 'ONLINE'"
            >
              <span>{{ camera.name }}</span>
              <el-tag 
                :type="camera.status === 'ONLINE' ? 'success' : 'danger'"
                size="small"
                style="margin-left: 10px"
              >
                {{ camera.status }}
              </el-tag>
            </el-option>
          </el-select>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showCreateSessionDialog = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="createSession"
          :loading="loading"
        >
          创建
        </el-button>
      </template>
    </el-dialog>

    <!-- 配置对话框 -->
    <el-dialog 
      v-model="showConfigDialog"
      title="人脸识别配置"
      width="800px"
    >
      <SmartAttendanceConfig @config-updated="loadConfig" />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  VideoCamera, Plus, User, VideoPlay, VideoPause,
  Setting, Refresh, Loading
} from '@element-plus/icons-vue'
import SmartAttendanceConfig from './SmartAttendanceConfig.vue'


// 响应式数据
const loading = ref(false)
const currentSession = ref(null)
const activeCameras = ref([])
const availableCameras = ref([])
// 智能点名使用WebSocket实时流，不再需要cameraFrames
const detectedFaces = ref({})
const recentRecords = ref([])
const showCreateSessionDialog = ref(false)
const showConfigDialog = ref(false)

// 新增的智能点名相关数据
const selectedCameraId = ref(null)
const currentFrame = ref(null)
const isRecognizing = ref(false)
const chatMessages = ref([])
const currentMessage = ref('')
const isAiThinking = ref(false)
const chatHistoryRef = ref(null)
const websocketConnection = ref(null)
const multiCameraConnections = ref(new Map()) // 多摄像头WebSocket连接管理
// 智能点名使用WebSocket实时流，不再需要刷新频率和错误计数

// 表单数据
const sessionForm = reactive({
  name: '',
  description: '',
  camera_ids: []
})

const sessionRules = {
  name: [
    { required: true, message: '请输入会话名称', trigger: 'blur' }
  ],
  camera_ids: [
    { required: true, message: '请选择至少一个摄像头', trigger: 'change' }
  ]
}

// 定时器 - 智能点名只需要记录更新定时器
let recordsUpdateTimer = null

// 计算属性
const sessionFormRef = ref(null)

// 方法
const loadSessions = async () => {
  try {
    const response = await fetch('/api/v1/smart-attendance/api/sessions/?status=ACTIVE')
    if (response.ok) {
      const data = await response.json()
      if (data.results && data.results.length > 0) {
        currentSession.value = data.results[0]
        activeCameras.value = currentSession.value.cameras_info || []
        // 智能点名使用WebSocket实时流，不需要定时器更新
      }
    }
  } catch (error) {
    console.error('加载会话失败:', error)
    ElMessage.error('加载会话失败')
  }
}

const loadAvailableCameras = async () => {
  try {
    loading.value = true
    const response = await fetch('/api/v1/cameras/cameras/')
    if (response.ok) {
      const data = await response.json()
      // 只显示已启用的摄像头（状态为ONLINE）
      availableCameras.value = (data.results || data || []).filter(camera => camera.status === 'ONLINE')
      console.log('加载已启用摄像头成功:', availableCameras.value)

      if (availableCameras.value.length === 0) {
        ElMessage.warning('当前没有已启用的摄像头，请先在设备管理中启用摄像头')
      } else {
        ElMessage.success(`成功加载 ${availableCameras.value.length} 个已启用摄像头`)
      }
    } else {
      console.error('加载摄像头失败:', response.status, response.statusText)
      ElMessage.error('加载摄像头失败')
    }
  } catch (error) {
    console.error('加载摄像头列表失败:', error)
    ElMessage.error('加载摄像头失败')
  } finally {
    loading.value = false
  }
}

const refreshCameras = async () => {
  await loadAvailableCameras()
  ElMessage.success('摄像头列表已刷新')
}

// 摄像头选择和控制方法
const onCameraChange = async (cameraId) => {
  console.log('选择摄像头:', cameraId)
  selectedCameraId.value = cameraId
  if (cameraId) {
    await startCameraPreview()
  } else {
    stopCameraPreview()
  }
}

const startCameraPreview = async () => {
  if (!selectedCameraId.value) return

  try {
    // 获取选中的摄像头信息
    const selectedCamera = availableCameras.value.find(cam => cam.id === selectedCameraId.value)
    if (!selectedCamera) {
      ElMessage.error('摄像头信息不存在')
      return
    }

    console.log(`启动摄像头预览: ${selectedCamera.name} (类型: ${selectedCamera.device_type})`)

    // 智能点名统一使用WebSocket实时流，不区分摄像头类型
    // 与监控大屏一样的实时流方式
    await startWebSocketStream(selectedCamera)

    console.log('摄像头预览启动成功')
  } catch (error) {
    console.error('启动摄像头预览失败:', error)
    ElMessage.error('启动摄像头预览失败')
  }
}

const startWebSocketStream = async (camera) => {
  // 关闭现有连接
  if (websocketConnection.value) {
    websocketConnection.value.close()
    websocketConnection.value = null
  }

  try {
    console.log(`🔌 智能点名WebSocket连接: ${camera.name}`)

    // 使用Django Channels智能点名专用WebSocket连接
    const wsUrl = `ws://localhost:8001/ws/smart-attendance/camera/${camera.id}/stream/`
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      console.log(`✅ 智能点名WebSocket连接成功: ${camera.name}`)
      websocketConnection.value = ws
      ElMessage.success(`${camera.name}: 智能点名高清流连接成功`)

      // 发送启动流命令
      ws.send(JSON.stringify({
        action: 'start_stream'
      }))
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'smart_attendance_frame' && data.data) {
          // 智能点名专用高质量画面
          currentFrame.value = `data:image/jpeg;base64,${data.data}`
          console.log(`📹 智能点名高清帧: ${data.camera_name || camera.name} (${data.quality}, ${data.fps})`)
        } else if (data.type === 'message') {
          console.log(`💬 智能点名消息: ${data.message}`)
        } else if (data.type === 'error') {
          console.error(`❌ 智能点名错误: ${data.error}`)
          ElMessage.error(`摄像头错误: ${data.error}`)
        }
      } catch (error) {
        console.error('智能点名WebSocket消息解析失败:', error)
      }
    }

    ws.onerror = (error) => {
      console.error('智能点名WebSocket连接错误:', error)
      ElMessage.error('智能点名实时流连接失败，请检查网络连接')
      websocketConnection.value = null
    }

    ws.onclose = () => {
      console.log('智能点名WebSocket连接已关闭')
      websocketConnection.value = null
    }

  } catch (error) {
    console.error('智能点名WebSocket连接失败:', error)
    ElMessage.error('智能点名实时流连接失败')
  }
}

// 智能点名完全使用WebSocket实时流，不再需要HTTP模式

const stopCameraPreview = () => {
  // 关闭WebSocket连接 - 智能点名只使用WebSocket实时流
  if (websocketConnection.value) {
    // 发送停止流命令
    try {
      websocketConnection.value.send(JSON.stringify({
        action: 'stop_stream'
      }))
    } catch (error) {
      console.warn('发送停止流命令失败:', error)
    }

    websocketConnection.value.close()
    websocketConnection.value = null
    console.log('智能点名WebSocket连接已关闭')
  }

  // 清空当前帧
  currentFrame.value = null
  console.log('智能点名摄像头预览已停止')
}

// 智能点名使用WebSocket实时流，不再需要定时更新帧的方法

const toggleRecognition = async () => {
  if (!selectedCameraId.value) {
    ElMessage.warning('请先选择摄像头')
    return
  }

  if (isRecognizing.value) {
    await stopRecognition()
  } else {
    await startRecognition()
  }
}

const startRecognition = async () => {
  try {
    loading.value = true

    // 创建临时会话进行识别
    const sessionData = {
      name: `智能点名-${new Date().toLocaleString()}`,
      description: '智能点名临时会话',
      camera_ids: [selectedCameraId.value]
    }

    const response = await fetch('/api/v1/smart-attendance/api/sessions/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(sessionData)
    })

    if (response.ok) {
      const session = await response.json()
      currentSession.value = session
      isRecognizing.value = true

      // 开始会话
      await fetch(`/api/v1/smart-attendance/api/sessions/${session.id}/start_session/`, {
        method: 'POST'
      })

      ElMessage.success('开始智能识别')

      // 开始处理帧
      startFrameProcessing()
    } else {
      const error = await response.json()
      ElMessage.error(error.message || '启动识别失败')
    }
  } catch (error) {
    console.error('启动识别失败:', error)
    ElMessage.error('启动识别失败')
  } finally {
    loading.value = false
  }
}

const stopRecognition = async () => {
  try {
    loading.value = true

    if (currentSession.value) {
      await fetch(`/api/v1/smart-attendance/api/sessions/${currentSession.value.id}/stop_session/`, {
        method: 'POST'
      })
    }

    // 关闭所有多摄像头WebSocket连接
    if (multiCameraConnections.value && multiCameraConnections.value.size > 0) {
      multiCameraConnections.value.forEach((ws, cameraId) => {
        try {
          if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ action: 'stop_stream' }))
            ws.close()
          }
        } catch (error) {
          console.warn(`关闭摄像头 ${cameraId} WebSocket连接失败:`, error)
        }
      })
      multiCameraConnections.value.clear()
      console.log('已关闭所有多摄像头WebSocket连接')
    }

    // 关闭单摄像头WebSocket连接（兼容）
    if (websocketConnection.value) {
      try {
        websocketConnection.value.send(JSON.stringify({ action: 'stop_stream' }))
        websocketConnection.value.close()
        websocketConnection.value = null
      } catch (error) {
        console.warn('关闭单摄像头WebSocket连接失败:', error)
      }
    }

    isRecognizing.value = false
    currentSession.value = null
    activeCameras.value = []
    detectedFaces.value = {}

    // 停止帧处理
    stopFrameProcessing()

    ElMessage.success('停止智能识别')
  } catch (error) {
    console.error('停止识别失败:', error)
    ElMessage.error('停止识别失败')
  } finally {
    loading.value = false
  }
}

// 智能点名使用WebSocket实时流，不再需要frameProcessingTimer

const startFrameProcessing = () => {
  // 智能点名使用WebSocket实时流，不再需要定时器处理帧
  // 帧处理将通过WebSocket实时流数据进行
  console.log('智能点名使用WebSocket实时流，无需定时器处理帧')
}

const stopFrameProcessing = () => {
  // 智能点名使用WebSocket实时流，无需停止定时器
  console.log('智能点名使用WebSocket实时流，无需停止定时器')
}

// AI对话相关方法
const sendMessage = async () => {
  if (!currentMessage.value.trim()) return

  const userMessage = {
    type: 'user',
    content: currentMessage.value,
    timestamp: new Date()
  }

  chatMessages.value.push(userMessage)
  const messageContent = currentMessage.value
  currentMessage.value = ''

  // 滚动到底部
  scrollToBottom()

  try {
    isAiThinking.value = true

    // 调用智能点名AI接口
    const response = await fetch('/api/v1/smart-attendance/api/chat/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        message: messageContent,
        history: chatMessages.value.slice(-20).map(msg => ({
          type: msg.type,
          content: msg.content
        }))
      })
    })

    if (response.ok) {
      const result = await response.json()

      if (result.success) {
        const aiMessage = {
          type: 'ai',
          content: result.response || result.message || '抱歉，我无法理解您的指令。',
          timestamp: new Date(),
          model: result.model || 'unknown',
          reasoning: result.reasoning || '',
          actions: result.actions || []
        }

        chatMessages.value.push(aiMessage)

        // 如果有推理过程，显示推理信息
        if (result.reasoning) {
          console.log('AI推理过程:', result.reasoning)
        }

        // 处理AI服务返回的action和data
        if (result.action && result.data) {
          await handleAiServiceAction(result.action, result.data, messageContent)
        } else {
          // 根据AI回复执行相应操作（兼容旧版本）
          await executeAiAction(result.response || result.message, messageContent)
        }

        if (result.note) {
          console.log('AI服务提示:', result.note)
        }
      } else {
        const aiMessage = {
          type: 'ai',
          content: result.error || '抱歉，AI服务出现错误。',
          timestamp: new Date()
        }
        chatMessages.value.push(aiMessage)
      }
    } else {
      const aiMessage = {
        type: 'ai',
        content: '抱歉，AI服务暂时不可用。',
        timestamp: new Date()
      }
      chatMessages.value.push(aiMessage)
    }
  } catch (error) {
    console.error('发送消息失败:', error)
    const aiMessage = {
      type: 'ai',
      content: '抱歉，发送消息失败。',
      timestamp: new Date()
    }
    chatMessages.value.push(aiMessage)
  } finally {
    isAiThinking.value = false
    scrollToBottom()
  }
}

const handleAiServiceAction = async (action, data, userMessage) => {
  try {
    console.log('处理AI服务action:', action, data)

    if (action === 'start_attendance') {
      // 处理点名开始action
      if (data.multi_camera_mode) {
        // 多摄像头模式
        await startMultiCameraRecognition(data)
        chatMessages.value.push({
          type: 'system',
          content: `✅ 已启动多摄像头智能点名 (${data.target_persons?.length || 0}人)`,
          timestamp: new Date()
        })
      } else {
        // 单摄像头模式（兼容）
        await startRecognition()
        chatMessages.value.push({
          type: 'system',
          content: '✅ 已启动智能识别',
          timestamp: new Date()
        })
      }
    } else if (action === 'stop_attendance') {
      await stopRecognition()
      chatMessages.value.push({
        type: 'system',
        content: '⏹️ 已停止智能识别',
        timestamp: new Date()
      })
    } else {
      // 其他action使用原有逻辑
      await executeAiAction('', userMessage)
    }
  } catch (error) {
    console.error('处理AI服务action失败:', error)
  }
}

const startMultiCameraRecognition = async (data) => {
  try {
    console.log('启动多摄像头识别:', data)

    // 获取所有在线摄像头
    await refreshCameras()

    if (availableCameras.value.length === 0) {
      ElMessage.warning('没有可用的摄像头')
      return
    }

    // 设置当前会话信息
    currentSession.value = {
      id: data.session_id,
      status: 'ACTIVE',
      target_persons: data.target_persons || [],
      timeout_seconds: data.timeout_seconds || 30
    }

    // 启动所有可用摄像头的WebSocket连接
    activeCameras.value = availableCameras.value
    isRecognizing.value = true

    // 为每个摄像头启动WebSocket连接
    for (const camera of availableCameras.value) {
      await startWebSocketStreamForCamera(camera)
    }

    ElMessage.success(`已启动 ${availableCameras.value.length} 个摄像头进行智能点名`)
  } catch (error) {
    console.error('启动多摄像头识别失败:', error)
    ElMessage.error('启动多摄像头识别失败')
  }
}

const startWebSocketStreamForCamera = async (camera) => {
  try {
    console.log(`🔌 启动摄像头WebSocket连接: ${camera.name}`)

    // 使用Django Channels智能点名专用WebSocket连接
    const wsUrl = `ws://localhost:8001/ws/smart-attendance/camera/${camera.id}/stream/`
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      console.log(`✅ 摄像头 ${camera.name} WebSocket连接成功`)

      // 发送启动流命令
      ws.send(JSON.stringify({
        action: 'start_stream'
      }))
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'smart_attendance_frame' && data.data) {
          // 更新对应摄像头的画面
          if (camera.id === selectedCameraId.value) {
            currentFrame.value = `data:image/jpeg;base64,${data.data}`
          }
        } else if (data.type === 'face_detected') {
          // 处理人脸检测结果
          handleFaceDetectionResult(camera.id, data)
        } else if (data.type === 'error') {
          console.error(`❌ 摄像头 ${camera.name} 错误: ${data.error}`)
        }
      } catch (error) {
        console.error(`摄像头 ${camera.name} WebSocket消息解析失败:`, error)
      }
    }

    ws.onerror = (error) => {
      console.error(`摄像头 ${camera.name} WebSocket连接错误:`, error)
    }

    ws.onclose = () => {
      console.log(`摄像头 ${camera.name} WebSocket连接已关闭`)
    }

    // 存储WebSocket连接（如果需要管理多个连接）
    if (!multiCameraConnections.value) {
      multiCameraConnections.value = new Map()
    }
    multiCameraConnections.value.set(camera.id, ws)

  } catch (error) {
    console.error(`启动摄像头 ${camera.name} WebSocket连接失败:`, error)
  }
}

const handleFaceDetectionResult = (cameraId, data) => {
  try {
    console.log(`摄像头 ${cameraId} 检测到人脸:`, data)

    // 更新检测到的人脸数据
    if (!detectedFaces.value[cameraId]) {
      detectedFaces.value[cameraId] = []
    }

    // 添加新的人脸检测结果
    if (data.faces && Array.isArray(data.faces)) {
      detectedFaces.value[cameraId] = data.faces
    }

    // 如果有识别成功的人员，显示通知
    if (data.recognized_persons && Array.isArray(data.recognized_persons)) {
      data.recognized_persons.forEach(person => {
        ElMessage.success(`✅ ${person.name} 签到成功 (置信度: ${(person.confidence * 100).toFixed(1)}%)`)

        // 添加到聊天记录
        chatMessages.value.push({
          type: 'system',
          content: `🎯 识别成功: ${person.name} (${person.prisoner_number}) - 置信度: ${(person.confidence * 100).toFixed(1)}%`,
          timestamp: new Date()
        })
      })
    }

    // 刷新考勤记录
    loadRecentRecords()

  } catch (error) {
    console.error('处理人脸检测结果失败:', error)
  }
}

const executeAiAction = async (aiResponse, userMessage) => {
  try {
    const lowerResponse = aiResponse.toLowerCase()
    const lowerMessage = userMessage.toLowerCase()

    // 根据AI回复和用户消息执行相应操作
    if ((lowerResponse.includes('开始识别') || lowerResponse.includes('启动点名') ||
         lowerMessage.includes('开始点名') || lowerMessage.includes('开始识别')) && !isRecognizing.value) {
      await startRecognition()
      chatMessages.value.push({
        type: 'system',
        content: '✅ 已启动智能识别',
        timestamp: new Date()
      })
    } else if ((lowerResponse.includes('停止识别') || lowerResponse.includes('停止点名') ||
               lowerMessage.includes('停止点名') || lowerMessage.includes('停止识别')) && isRecognizing.value) {
      await stopRecognition()
      chatMessages.value.push({
        type: 'system',
        content: '⏹️ 已停止智能识别',
        timestamp: new Date()
      })
    } else if (lowerMessage.includes('刷新摄像头') || lowerMessage.includes('更新摄像头')) {
      await refreshCameras()
      chatMessages.value.push({
        type: 'system',
        content: '🔄 摄像头列表已刷新',
        timestamp: new Date()
      })
    } else if (lowerMessage.includes('加载记录') || lowerMessage.includes('查看记录')) {
      await loadRecentRecords()
      chatMessages.value.push({
        type: 'system',
        content: '📋 识别记录已加载',
        timestamp: new Date()
      })
    }
  } catch (error) {
    console.error('执行AI操作失败:', error)
  }
}

const clearChat = () => {
  chatMessages.value = []
  ElMessage.success('对话已清空')
}

const scrollToBottom = () => {
  setTimeout(() => {
    if (chatHistoryRef.value) {
      chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight
    }
  }, 100)
}

const formatTime = (timestamp) => {
  if (!timestamp) return ''
  const date = new Date(timestamp)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

const createSession = async () => {
  if (!sessionFormRef.value) return
  
  try {
    await sessionFormRef.value.validate()
    loading.value = true
    
    const response = await fetch('/api/v1/smart-attendance/api/sessions/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(sessionForm)
    })
    
    if (response.ok) {
      ElMessage.success('会话创建成功')
      showCreateSessionDialog.value = false
      resetSessionForm()
      await loadSessions()
    } else {
      const error = await response.json()
      ElMessage.error(error.message || '创建会话失败')
    }
  } catch (error) {
    console.error('创建会话失败:', error)
    ElMessage.error('创建会话失败')
  } finally {
    loading.value = false
  }
}

const resetSessionForm = () => {
  sessionForm.name = ''
  sessionForm.description = ''
  sessionForm.camera_ids = []
}

const startSession = async () => {
  if (!currentSession.value) return
  
  try {
    loading.value = true
    const response = await fetch(`/api/v1/smart-attendance/api/sessions/${currentSession.value.id}/start_session/`, {
      method: 'POST'
    })
    
    if (response.ok) {
      ElMessage.success('考勤会话已开始')
      await loadSessions()
    } else {
      const error = await response.json()
      ElMessage.error(error.message || '开始会话失败')
    }
  } catch (error) {
    console.error('开始会话失败:', error)
    ElMessage.error('开始会话失败')
  } finally {
    loading.value = false
  }
}

const pauseSession = async () => {
  if (!currentSession.value) return
  
  try {
    loading.value = true
    const response = await fetch(`/api/v1/smart-attendance/api/sessions/${currentSession.value.id}/pause_session/`, {
      method: 'POST'
    })
    
    if (response.ok) {
      ElMessage.success('考勤会话已暂停')
      await loadSessions()
    } else {
      const error = await response.json()
      ElMessage.error(error.message || '暂停会话失败')
    }
  } catch (error) {
    console.error('暂停会话失败:', error)
    ElMessage.error('暂停会话失败')
  } finally {
    loading.value = false
  }
}

const stopSession = async () => {
  if (!currentSession.value) return
  
  try {
    await ElMessageBox.confirm('确定要停止当前考勤会话吗？', '确认操作', {
      type: 'warning'
    })
    
    loading.value = true
    const response = await fetch(`/api/v1/smart-attendance/api/sessions/${currentSession.value.id}/stop_session/`, {
      method: 'POST'
    })
    
    if (response.ok) {
      ElMessage.success('考勤会话已停止')
      // 智能点名使用WebSocket实时流，无需stopFrameUpdates
      currentSession.value = null
      activeCameras.value = []
    } else {
      const error = await response.json()
      ElMessage.error(error.message || '停止会话失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('停止会话失败:', error)
      ElMessage.error('停止会话失败')
    }
  } finally {
    loading.value = false
  }
}

// 工具方法
const getStatusType = (status) => {
  const types = {
    'ACTIVE': 'success',
    'PAUSED': 'warning',
    'STOPPED': 'info',
    'COMPLETED': 'success'
  }
  return types[status] || 'info'
}

const getConfidenceType = (level) => {
  const types = {
    'HIGH': 'success',
    'MEDIUM': 'warning',
    'LOW': 'danger'
  }
  return types[level] || 'info'
}



const getCameraStats = (cameraId) => {
  // 这里应该从统计数据中获取
  return {
    detections: 0,
    persons: 0
  }
}

const getFaceBoxStyle = (location) => {
  // 根据人脸位置计算样式
  return {
    position: 'absolute',
    left: `${location.left}px`,
    top: `${location.top}px`,
    width: `${location.right - location.left}px`,
    height: `${location.bottom - location.top}px`,
    border: '2px solid #67C23A',
    borderRadius: '4px'
  }
}

// 智能点名使用WebSocket实时流，不再需要定时器更新方法



const loadRecentRecords = async () => {
  if (!currentSession.value) {
    recentRecords.value = []
    return
  }

  try {
    const response = await fetch(`/api/v1/smart-attendance/api/records/?session_id=${currentSession.value.id}&ordering=-detected_at&limit=10`)
    if (response.ok) {
      const data = await response.json()
      recentRecords.value = data.results || []
    }
  } catch (error) {
    console.error('加载考勤记录失败:', error)
  }
}

const refreshRecords = () => {
  loadRecentRecords()
}

const viewRecord = (record) => {
  // 查看考勤记录详情
  console.log('查看记录:', record)
}

const loadConfig = () => {
  // 重新加载配置
  console.log('配置已更新')
}

// 生命周期
onMounted(() => {
  loadSessions()
  loadAvailableCameras()
  loadRecentRecords()
  
  // 定期刷新记录
  recordsUpdateTimer = setInterval(loadRecentRecords, 5000)
})

onUnmounted(() => {
  // 清理WebSocket连接
  stopCameraPreview()

  // 清理记录更新定时器
  if (recordsUpdateTimer) {
    clearInterval(recordsUpdateTimer)
  }
})
</script>

<style lang="scss" scoped>
.smart-attendance-container {
  padding: 15px;
  background: #f8f9fa;
  min-height: calc(100vh - 60px);
  max-width: 1400px;
  margin: 0 auto;
  zoom: 0.85; /* 整体缩放到85%，解决页面过大问题 */
}

.page-header {
  text-align: center;
  margin-bottom: 20px;
  padding: 20px;
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.page-title {
  font-size: 24px;
  font-weight: 700;
  margin: 0 0 8px 0;
  color: #2c3e50;

  .el-icon {
    margin-right: 10px;
    color: #409EFF;
  }
}

.page-description {
  font-size: 16px;
  color: #7f8c8d;
  margin: 0;
}

.main-content {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 20px;
  margin-bottom: 20px;
}

.camera-section, .chat-section {
  .el-card {
    border-radius: 12px;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  color: #2c3e50;
}

.camera-selector {
  margin-bottom: 20px;
}

.no-cameras-tip {
  margin-top: 15px;

  .el-alert {
    border-radius: 8px;
  }

  p {
    margin: 0;
    line-height: 1.5;
  }

  a {
    text-decoration: none;
    font-weight: 500;

    &:hover {
      text-decoration: underline;
    }
  }
}

.camera-preview {
  margin-bottom: 20px;
}

.preview-container {
  position: relative;
  width: 100%;
  height: 280px;
  background: #f5f5f5;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

.preview-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.preview-loading {
  text-align: center;
  color: #909399;

  .el-icon {
    font-size: 32px;
    margin-bottom: 10px;
  }

  p {
    margin: 0;
    font-size: 14px;
  }
}

.camera-controls {
  text-align: center;
}

.chat-history {
  height: 350px;
  overflow-y: auto;
  padding: 10px;
  background: #f8f9fa;
  border-radius: 8px;
  margin-bottom: 15px;
}

.message {
  display: flex;
  margin-bottom: 15px;

  &.user {
    justify-content: flex-end;

    .message-content {
      background: #409EFF;
      color: white;
      margin-left: 50px;
    }
  }

  &.ai, &.system {
    justify-content: flex-start;

    .message-content {
      background: white;
      color: #2c3e50;
      margin-right: 50px;
    }
  }
}

.message-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 10px;
  flex-shrink: 0;

  .el-icon {
    font-size: 16px;
    color: #909399;
  }
}

.message-content {
  max-width: 70%;
  padding: 10px 15px;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.message-text {
  font-size: 14px;
  line-height: 1.5;
  margin-bottom: 5px;
}

.message-time {
  font-size: 12px;
  opacity: 0.7;
}

.model-info {
  color: #409EFF;
  font-weight: 500;
}

.ai-reasoning {
  margin-top: 10px;
  border-left: 3px solid #409EFF;
  padding-left: 10px;
}

.reasoning-content {
  background: #f8f9fa;
  padding: 10px;
  border-radius: 4px;
  font-size: 13px;
  color: #666;
  white-space: pre-wrap;
}

.ai-actions {
  margin-top: 10px;
  padding: 8px;
  background: #f0f9ff;
  border-radius: 4px;
  border-left: 3px solid #10b981;
}

.actions-title {
  font-size: 13px;
  font-weight: 500;
  color: #059669;
  margin-bottom: 5px;
}

.action-item {
  display: flex;
  align-items: center;
  margin-bottom: 5px;
}

.action-desc {
  margin-left: 8px;
  font-size: 12px;
  color: #666;
}

.chat-input {
  .input-actions {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 10px;
  }

  .input-tip {
    font-size: 12px;
    color: #909399;
  }
}

.camera-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

.camera-item {
  .camera-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-weight: 600;
  }

  .camera-preview {
    height: 240px;
    background: #f5f5f5;
    border-radius: 8px;
    overflow: hidden;
    position: relative;
    margin-bottom: 15px;
  }

  .preview-offline {
    height: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: #909399;

    .el-icon {
      font-size: 48px;
      margin-bottom: 10px;
    }
  }

  .face-box {
    position: absolute;
    border: 2px solid #67C23A;
    border-radius: 4px;

    .face-info {
      position: absolute;
      top: -25px;
      left: 0;
      background: rgba(103, 194, 58, 0.9);
      color: white;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 12px;
      white-space: nowrap;
    }
  }

  .camera-stats {
    .stat-row {
      display: flex;
      justify-content: space-between;
      font-size: 14px;
      color: #606266;
    }
  }
}

.attendance-records {
  .el-card {
    border-radius: 12px;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  }
}

@media (max-width: 768px) {
  .main-content {
    grid-template-columns: 1fr;
  }

  .camera-grid {
    grid-template-columns: 1fr;
  }
}
</style>
