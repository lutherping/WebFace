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

            <!-- 超时设置 -->
            <div class="timeout-setting" style="margin-top: 15px;">
              <div class="setting-label">
                <el-icon><Timer /></el-icon>
                <span>点名超时设置</span>
              </div>
              <div class="setting-control">
                <el-input-number
                  v-model="attendanceTimeout"
                  :min="10"
                  :max="300"
                  :step="5"
                  controls-position="right"
                  style="width: 120px"
                  @change="onTimeoutChange"
                />
                <span style="margin-left: 8px; color: #666; font-size: 12px;">秒</span>
                <el-tooltip content="设置点名超时时间，超时后自动结束点名" placement="top">
                  <el-icon style="margin-left: 5px; color: #909399; cursor: help;"><QuestionFilled /></el-icon>
                </el-tooltip>
              </div>
            </div>

            <!-- 倒计时显示 -->
            <div v-if="countdownTimer && remainingTime > 0" class="countdown-display" style="margin-top: 15px;">
              <div class="countdown-label">
                <el-icon><Clock /></el-icon>
                <span>点名倒计时</span>
              </div>
              <div class="countdown-time">
                <el-tag
                  :type="remainingTime <= 10 ? 'danger' : remainingTime <= 30 ? 'warning' : 'success'"
                  size="large"
                  effect="dark"
                >
                  {{ Math.floor(remainingTime / 60) }}:{{ String(remainingTime % 60).padStart(2, '0') }}
                </el-tag>
              </div>
            </div>
          </div>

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

          <!-- 摄像头预览 -->
          <div class="camera-preview" v-if="selectedCameraId">
            <!-- 状态指示器 -->
            <div class="camera-status">
              <div class="status-indicator" :class="{ 'active': currentFrame }">
                <div class="status-dot"></div>
                <span>{{ currentFrame ? '摄像头在线' : '连接中...' }}</span>
              </div>
              <div class="camera-info">
                <span>{{ getCameraName(selectedCameraId) }}</span>
              </div>
            </div>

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
                <p class="loading-tip">请确保摄像头已正确连接并启用</p>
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
                <div
                  class="message-text"
                  v-if="message.type === 'ai'"
                  v-html="renderMarkdown(message.content)"
                ></div>
                <div
                  class="message-text"
                  v-else
                >{{ message.content }}</div>
                <div class="message-time">{{ formatTime(message.timestamp) }}</div>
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

    <!-- 识别结果展示 -->
    <div class="results-section" v-if="attendanceRecords.length > 0">
      <el-card class="results-card">
        <template #header>
          <div class="card-header">
            <span>识别结果</span>
            <el-button 
              type="success" 
              size="small"
              @click="exportResults"
              :icon="Download"
            >
              导出结果
            </el-button>
          </div>
        </template>
        
        <el-table :data="attendanceRecords" style="width: 100%">
          <el-table-column prop="person_name" label="姓名" width="120" />
          <el-table-column prop="detected_at" label="识别时间" width="180">
            <template #default="scope">
              {{ formatTime(scope.row.detected_at) }}
            </template>
          </el-table-column>
          <el-table-column prop="confidence" label="置信度" width="100">
            <template #default="scope">
              <el-tag :type="getConfidenceType(scope.row.confidence)">
                {{ (scope.row.confidence * 100).toFixed(1) }}%
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="camera_name" label="摄像头" width="150" />
          <el-table-column label="操作" width="120">
            <template #default="scope">
              <el-button 
                type="primary" 
                size="small"
                @click="viewRecord(scope.row)"
              >
                查看
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import {
  VideoCamera, User, VideoPlay, VideoPause,
  Setting, Refresh, Loading, Download, Timer, QuestionFilled, Clock
} from '@element-plus/icons-vue'

// 响应式数据
const loading = ref(false)
const selectedCameraId = ref(null)
const availableCameras = ref([])
const currentFrame = ref(null)
const isRecognizing = ref(false)
const attendanceRecords = ref([])
const attendanceTimeout = ref(30) // 默认30秒超时

// AI对话相关
const chatMessages = ref([])
const currentMessage = ref('')
const isAiThinking = ref(false)
const chatHistoryRef = ref(null)

// WebSocket连接变量
let websocketConnection = null

// 方法
const loadAvailableCameras = async () => {
  try {
    const response = await fetch('/api/v1/cameras/cameras/')
    if (response.ok) {
      const data = await response.json()
      // 只显示已启用的摄像头（状态为ONLINE）
      availableCameras.value = (data.results || data || []).filter(camera => camera.status === 'ONLINE')

      if (availableCameras.value.length === 0) {
        ElMessage.warning('当前没有已启用的摄像头，请先在设备管理中启用摄像头')
      } else {
        ElMessage.success(`成功加载 ${availableCameras.value.length} 个已启用摄像头`)
      }
    }
  } catch (error) {
    console.error('加载摄像头列表失败:', error)
    ElMessage.error('加载摄像头列表失败')
  }
}

const refreshCameras = () => {
  loadAvailableCameras()
}

const onCameraChange = (cameraId) => {
  if (cameraId) {
    startWebSocketStream(cameraId)
    addChatMessage('system', `已选择摄像头: ${getCameraName(cameraId)}`)
  } else {
    stopWebSocketStream()
  }
}

const getCameraName = (cameraId) => {
  const camera = availableCameras.value.find(c => c.id === cameraId)
  return camera ? camera.name : '未知摄像头'
}

const onTimeoutChange = (value) => {
  console.log(`⏰ 点名超时时间设置为: ${value}秒`)
  addChatMessage('system', `点名超时时间已设置为 ${value} 秒`)
}

const startWebSocketStream = async (cameraId) => {
  // 关闭现有连接
  if (websocketConnection) {
    websocketConnection.close()
    websocketConnection = null
  }

  try {
    console.log(`🔌 启动智能点名WebSocket实时流: 摄像头${cameraId}`)

    // 建立智能点名专用WebSocket连接
    const wsUrl = `ws://localhost:8001/ws/smart-attendance/camera/${cameraId}/stream/`
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      console.log(`✅ 智能点名WebSocket连接成功`)
      websocketConnection = ws

      // 发送启动流命令
      ws.send(JSON.stringify({
        action: 'start_stream'
      }))
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'smart_attendance_frame' && data.data) {
          // 智能点名专用高质量实时画面
          currentFrame.value = `data:image/jpeg;base64,${data.data}`

          // 处理人脸识别结果
          if (data.faces && data.faces.length > 0) {
            console.log(`👥 检测到 ${data.faces.length} 个人脸`)

            // 自动多人脸模式提示
            if (data.multi_face_mode) {
              console.log(`🔄 已自动启用多人脸识别模式`)
            }
          }

          // 显示点名状态
          if (data.attendance_status && data.attendance_status.active) {
            const status = data.attendance_status
            console.log(`📊 点名进度: ${status.detected_count}/${status.total_targets}`)
          }

        } else if (data.type === 'target_detected') {
          // 检测到目标人员
          const detected = data.newly_detected
          for (const person of detected) {
            addChatMessage('system', `✅ 检测到目标人员: ${person.name} (${person.prisoner_number}) - 自动签到成功`)
          }

          if (data.all_completed) {
            addChatMessage('system', `🎉 所有目标人员已检测完成！点名结束。`)
          }

        } else if (data.type === 'face_detected') {
          // 人脸识别成功通知
          const person = data.person_name
          const confidence = (data.confidence * 100).toFixed(1)
          const message = data.message || `✅ ${person} 签到成功！置信度: ${confidence}%`

          // 添加聊天消息
          addChatMessage('system', message)

          // 显示成功弹窗
          ElMessageBox.alert(
            `🎉 点名成功！\n\n姓名：${person}\n囚号：${data.prisoner_number}\n置信度：${confidence}%\n时间：${new Date().toLocaleString()}`,
            '点名成功提醒',
            {
              type: 'success',
              confirmButtonText: '确定',
              showClose: false,
              center: true
            }
          )

          // 播放成功提示音（如果浏览器支持）
          try {
            const audio = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBSuBzvLZiTYIG2m98OScTgwOUarm7blmGgU7k9n1unEiBC13yO/eizEIHWq+8+OWT')
            audio.play().catch(() => {}) // 忽略播放失败
          } catch (e) {}

        } else if (data.type === 'attendance_started') {
          // 点名开始通知
          console.log('🎯 收到点名开始通知')
          const targetPersons = data.data.target_persons || []
          const timeoutSeconds = data.data.timeout_seconds || 0

          // 初始化签到统计
          if (targetPersons.length > 0) {
            initAttendanceStats(targetPersons)
            console.log(`📊 初始化签到统计: ${targetPersons.length} 人`)
          }

          // 启动倒计时
          if (timeoutSeconds > 0) {
            startAttendanceCountdown(timeoutSeconds, targetPersons)
          }

          addChatMessage('system', `🎯 点名已开始，目标人员: ${targetPersons.map(p => p.name).join(', ')}`)

        } else if (data.type === 'person_checked_in') {
          // 个人签到成功通知
          const message = data.message || `✅ ${data.data.person_name} 签到成功！`
          const personName = data.data.person_name
          const prisonerNumber = data.data.prisoner_number
          const confidence = (data.data.confidence * 100).toFixed(1)
          const remainingCount = data.data.remaining_count || 0

          // 更新签到统计（使用人员ID）
          const personId = data.data.person_id
          if (personId) {
            updateAttendanceStats(personId, personName)
          } else {
            // 兼容旧版本，使用姓名查找ID
            const targetPerson = attendanceStats.value.targetPersons.find(p => p.name === personName)
            if (targetPerson) {
              updateAttendanceStats(targetPerson.id, personName)
            }
          }

          // 添加聊天消息
          addChatMessage('system', message)

          // 显示签到成功弹窗（使用前端统计数据）
          const currentStats = attendanceStats.value
          const remainingPersons = currentStats.totalCount - currentStats.checkedInCount

          ElMessageBox.alert(
            `✅ 签到成功！\n\n姓名：${personName}\n囚号：${prisonerNumber}\n置信度：${confidence}%\n\n📊 签到进度：\n已签到：${currentStats.checkedInCount} 人\n剩余：${remainingPersons} 人\n总计：${currentStats.totalCount} 人\n\n时间：${new Date().toLocaleString()}`,
            '签到成功提醒',
            {
              type: 'success',
              confirmButtonText: '确定',
              showClose: false,
              center: true
            }
          )

          // 播放成功提示音
          try {
            const audio = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBSuBzvLZiTYIG2m98OScTgwOUarm7blmGgU7k9n1unEiBC13yO/eizEIHWq+8+OWT')
            audio.play().catch(() => {}) // 忽略播放失败
          } catch (e) {}

        } else if (data.type === 'attendance_completed') {
          // 点名完成通知
          const message = data.message || '🎉 点名完成！所有人员已签到'

          // 优先使用后端返回的准确数据，如果没有则使用前端统计数据
          const currentStats = attendanceStats.value
          const totalCount = data.data?.total_count || currentStats.totalCount
          const detectedCount = data.data?.detected_count || currentStats.checkedInCount
          const completionRate = data.data?.completion_rate || (totalCount > 0 ? (detectedCount / totalCount * 100) : 0)

          console.log(`📊 点名完成统计 - 总人数: ${totalCount}, 签到人数: ${detectedCount}, 完成率: ${completionRate.toFixed(1)}%`)

          // 立即停止倒计时
          if (countdownTimer.value) {
            clearInterval(countdownTimer.value)
            countdownTimer.value = null
            remainingTime.value = 0
            console.log('✅ 点名完成，倒计时已停止')
          }

          // 停止识别
          if (isRecognizing.value) {
            isRecognizing.value = false
            console.log('✅ 点名完成，识别已停止')
          }

          // 添加聊天消息
          addChatMessage('system', message)

          // 显示完成弹窗
          ElMessageBox.alert(
            `🎉 点名全部完成！\n\n总人数：${totalCount} 人\n签到人数：${detectedCount} 人\n完成率：${completionRate.toFixed(1)}%\n完成时间：${new Date().toLocaleString()}`,
            '点名完成通知',
            {
              type: 'success',
              confirmButtonText: '确定',
              showClose: false,
              center: true
            }
          )

          // 重置签到统计
          resetAttendanceStats()

        } else if (data.type === 'attendance_timeout') {
          // 处理点名超时
          console.log(`⏰ 点名超时: ${data.message}`)

          // 立即停止倒计时
          if (countdownTimer.value) {
            clearInterval(countdownTimer.value)
            countdownTimer.value = null
            remainingTime.value = 0
            console.log('⏰ 点名超时，倒计时已停止')
          }

          // 停止识别
          if (isRecognizing.value) {
            isRecognizing.value = false
            console.log('⏰ 点名超时，识别已停止')
          }

          // 添加聊天消息
          addChatMessage('system', `⏰ ${data.message}`)

          // 优先使用后端返回的准确数据，如果没有则使用前端统计数据
          const currentStats = attendanceStats.value
          const detectedCount = data.detected_count || currentStats.checkedInCount
          const targetCount = data.target_count || currentStats.totalCount
          const timeoutSeconds = data.timeout_seconds || 0
          const undetectedPersons = data.undetected_persons || []

          console.log(`⏰ 点名超时统计 - 总人数: ${targetCount}, 已签到: ${detectedCount}, 未签到: ${targetCount - detectedCount}`)

          // 显示超时弹窗
          const undetectedList = undetectedPersons.length > 0
            ? `\n\n未签到人员：\n${undetectedPersons.map(p => `• ${p.name} (${p.prisoner_number})`).join('\n')}`
            : ''

          ElMessageBox.alert(
            `⏰ 点名时间已到！\n\n总人数：${targetCount} 人\n已签到：${detectedCount} 人\n未签到：${targetCount - detectedCount} 人\n超时时间：${timeoutSeconds} 秒\n结束时间：${new Date().toLocaleString()}${undetectedList}`,
            '点名超时通知',
            {
              type: 'warning',
              confirmButtonText: '确定',
              showClose: false,
              center: true
            }
          )

          // 重置签到统计
          resetAttendanceStats()

        } else if (data.type === 'message') {
          console.log(`💬 智能点名消息: ${data.message}`)
        } else if (data.type === 'error') {
          console.error(`❌ 智能点名错误: ${data.error}`)
          addChatMessage('system', `摄像头错误: ${data.error}`)
        }
      } catch (error) {
        console.error('智能点名WebSocket消息解析失败:', error)
      }
    }

    ws.onerror = (error) => {
      console.error('智能点名WebSocket连接错误:', error)
      addChatMessage('system', '实时流连接失败，请检查网络连接')
      websocketConnection = null
    }

    ws.onclose = () => {
      console.log('智能点名WebSocket连接已关闭')
      websocketConnection = null
    }

  } catch (error) {
    console.error('智能点名WebSocket连接失败:', error)
    addChatMessage('system', '实时流连接失败')
  }
}

const stopWebSocketStream = () => {
  if (websocketConnection) {
    // 发送停止流命令
    try {
      websocketConnection.send(JSON.stringify({
        action: 'stop_stream'
      }))
    } catch (error) {
      console.warn('发送停止流命令失败:', error)
    }

    websocketConnection.close()
    websocketConnection = null
    console.log('智能点名WebSocket连接已关闭')
  }

  // 清空当前帧
  currentFrame.value = null
}

// 智能点名使用WebSocket实时流，不再需要HTTP定时器更新方法

const toggleRecognition = async () => {
  if (isRecognizing.value) {
    await stopRecognition()
  } else {
    await startRecognition()
  }
}

const startRecognition = async () => {
  if (!selectedCameraId.value) {
    ElMessage.warning('请先选择摄像头')
    return
  }

  loading.value = true
  try {
    // 启动WebSocket连接
    await startWebSocketStream(selectedCameraId.value)

    isRecognizing.value = true
    addChatMessage('system', '开始人脸识别...')
    ElMessage.success('人脸识别已开始')

    // 发送开始识别命令到WebSocket
    if (websocketConnection) {
      websocketConnection.send(JSON.stringify({
        action: 'start_recognition',
        data: {
          camera_id: selectedCameraId.value
        }
      }))
    }
  } catch (error) {
    console.error('启动识别失败:', error)
    ElMessage.error('启动识别失败')
    isRecognizing.value = false
  } finally {
    loading.value = false
  }
}

const stopRecognition = async () => {
  loading.value = true
  try {
    // 发送停止识别命令到WebSocket
    if (websocketConnection) {
      websocketConnection.send(JSON.stringify({
        action: 'stop_recognition'
      }))
    }

    // 停止WebSocket连接
    stopWebSocketStream()

    isRecognizing.value = false
    addChatMessage('system', '人脸识别已停止')
    ElMessage.success('人脸识别已停止')
  } catch (error) {
    console.error('停止识别失败:', error)
    ElMessage.error('停止识别失败')
  } finally {
    loading.value = false
  }
}

// AI对话相关方法
const addChatMessage = (type, content) => {
  chatMessages.value.push({
    type,
    content,
    timestamp: new Date()
  })

  nextTick(() => {
    scrollToBottom()
  })
}

const scrollToBottom = () => {
  if (chatHistoryRef.value) {
    chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight
  }
}

const sendMessage = async () => {
  if (!currentMessage.value.trim()) return

  const userMessage = currentMessage.value.trim()
  addChatMessage('user', userMessage)
  currentMessage.value = ''

  isAiThinking.value = true

  // 设置一个保险超时，确保思考状态不会永远卡住
  const thinkingTimeout = setTimeout(() => {
    if (isAiThinking.value) {
      console.warn('AI思考超时，强制重置状态')
      isAiThinking.value = false
      addChatMessage('ai', '## ⏰ 请求超时\n\n系统响应时间过长，请重试。')
    }
  }, 125000) // 125秒超时

  try {
    // 构建上下文信息
    const context = {
      selectedCamera: selectedCameraId.value ? getCameraName(selectedCameraId.value) : null,
      selectedCameraId: selectedCameraId.value,
      isRecognizing: isRecognizing.value,
      attendanceCount: attendanceRecords.value.length,
      recentRecords: attendanceRecords.value.slice(0, 5),
      availableCameras: availableCameras.value.length,
      attendanceTimeout: attendanceTimeout.value
    }

    const aiResponse = await callAI(userMessage, context)
    addChatMessage('ai', aiResponse)

    // 不再自动执行AI建议的操作，避免误触发
    // await executeAICommand(aiResponse, userMessage)

    // 确保思考状态被重置
    isAiThinking.value = false

  } catch (error) {
    console.error('AI对话失败:', error)
    let errorMessage = '抱歉，我遇到了一些问题，请稍后再试。'

    if (error.message.includes('超时')) {
      errorMessage = '⏰ 请求超时，请检查网络连接后重试。'
    } else if (error.message.includes('网络')) {
      errorMessage = '🌐 网络连接异常，请检查网络后重试。'
    } else if (error.message.includes('API')) {
      errorMessage = '🔧 AI服务暂时不可用，请稍后重试。'
    }

    addChatMessage('ai', `## ❌ 系统异常\n\n${errorMessage}\n\n**错误详情**: ${error.message}\n\n**建议**: 请刷新页面或联系管理员。`)
  } finally {
    // 清除超时定时器
    clearTimeout(thinkingTimeout)
    // 确保思考状态被重置
    isAiThinking.value = false
  }
}

// 配置marked选项
marked.setOptions({
  breaks: true,
  gfm: true,
  sanitize: false
})

// 渲染Markdown为HTML
const renderMarkdown = (text) => {
  return marked(text)
}

const callAI = async (message, context) => {
  try {
    console.log('发送AI请求:', { message, context })

    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), 120000) // 120秒超时

    const response = await fetch('/api/v1/smart-attendance/api/chat/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        message: message,
        context: context
      }),
      signal: controller.signal
    })

    clearTimeout(timeoutId)

    console.log('AI响应状态:', response.status, response.statusText)

    if (!response.ok) {
      const errorText = await response.text()
      console.error('AI API响应错误:', errorText)
      throw new Error(`AI API调用失败: ${response.status} ${response.statusText}`)
    }

    const data = await response.json()
    console.log('AI响应数据:', data)

    if (!data.success) {
      throw new Error(data.error || 'AI服务异常')
    }

    // 处理AI指令操作（异步执行，不阻塞响应）
    if (data.action) {
      // 使用setTimeout异步执行，避免阻塞UI
      setTimeout(async () => {
        try {
          await handleAIAction(data.action, data.data || {})
        } catch (error) {
          console.error('处理AI指令失败:', error)
          addChatMessage('system', `❌ 执行操作失败: ${error.message}`)
        }
      }, 100)
    }

    return data.response
  } catch (error) {
    console.error('callAI详细错误:', error)
    if (error.name === 'AbortError') {
      throw new Error('请求超时，请稍后重试')
    }
    throw error
  }
}

const handleAIAction = async (action, data) => {
  console.log('处理AI指令:', action, data)

  try {
    switch (action) {
      case 'random_attendance_generated':
        // 随机点名生成完成
        if (data.attendance_list) {
          addChatMessage('system', `已生成${data.total_count}人的随机点名列表`)
          // 可以在这里更新UI显示点名列表
        }
        break

      case 'intelligent_attendance_started':
        // AI智能点名已启动
        if (data.auto_detection) {
          addChatMessage('system', `🤖 AI智能点名已启动，系统将自动检测${data.total_count}个目标人员`)
          addChatMessage('system', `⏰ 超时设置: ${data.timeout_seconds}秒，未检测到将自动标记缺席`)
          addChatMessage('system', `🎯 多人脸识别: 检测到2人以上时自动启用`)

          // 自动启动WebSocket流
          if (selectedCameraId.value) {
            startWebSocketStream(selectedCameraId.value)
            addChatMessage('system', `📹 已自动启动实时视频流，开始智能检测...`)
          }
        }
        break

      case 'start_attendance':
      case 'start_random_attendance':
      case 'start_name_attendance':
        // 点名指令 - 自动启动识别
        if (data.auto_start_recognition && selectedCameraId.value) {
          addChatMessage('system', '🚀 正在自动启动人脸识别...')

          // 自动启动识别
          await autoStartRecognition(data)

          if (data.persons && data.persons.length > 0) {
            addChatMessage('system', `🎯 随机点名已启动: ${data.persons.map(p => p.name).join(', ')}`)
          } else if (data.target_persons && data.target_persons.length > 0) {
            addChatMessage('system', `🎯 指定点名已启动: ${data.target_persons.map(p => p.name).join(', ')}`)
          }

          // 启动倒计时显示
          startAttendanceCountdown(data.timeout_seconds || attendanceTimeout.value, data.target_persons || data.persons)
        } else if (!selectedCameraId.value) {
          addChatMessage('system', '⚠️ 请先选择摄像头才能启动识别')
        }
        break

      case 'start_recognition':
        // 开始识别
        if (!isRecognizing.value) {
          await startRecognition()
          addChatMessage('system', '已启动人脸识别')
        }
        break

      case 'stop_recognition':
        // 停止识别
        if (isRecognizing.value) {
          await stopRecognition()
          addChatMessage('system', '已停止人脸识别')
        }
        break

      case 'multi_face_recognition_ready':
        // 多人脸识别准备就绪
        addChatMessage('system', `多人脸识别模式已准备就绪，最大检测${data.max_faces}人`)
        break

      case 'attendance_overview':
        // 考勤概览
        addChatMessage('system', `已显示考勤概览，共${data.unique_persons}人参与`)
        break

      case 'person_search_result':
        // 人员搜索结果
        addChatMessage('system', `搜索"${data.search_term}"找到${data.result_count}个结果`)
        break

      default:
        console.log('未知的AI指令:', action)
    }
  } catch (error) {
    console.error('执行AI指令失败:', error)
    addChatMessage('system', `执行操作失败: ${error.message}`)
  }
}

const executeAICommand = async (aiResponse, userMessage) => {
  const lowerResponse = aiResponse.toLowerCase()
  const lowerMessage = userMessage.toLowerCase()

  // 根据AI回复和用户消息执行相应操作
  if ((lowerResponse.includes('开始识别') || lowerMessage.includes('开始点名')) && !isRecognizing.value) {
    await startRecognition()
  } else if ((lowerResponse.includes('停止识别') || lowerMessage.includes('停止点名')) && isRecognizing.value) {
    await stopRecognition()
  } else if (lowerMessage.includes('刷新摄像头') || lowerMessage.includes('更新摄像头')) {
    await refreshCameras()
  } else if (lowerMessage.includes('导出') || lowerMessage.includes('下载')) {
    exportResults()
  } else if (lowerMessage.includes('清空') && lowerMessage.includes('记录')) {
    attendanceRecords.value = []
    addChatMessage('system', '识别记录已清空')
  }
}

const clearChat = () => {
  chatMessages.value = []
  addChatMessage('system', '欢迎使用智能点名系统！请选择摄像头开始识别。')
}

// 自动启动识别功能
const autoStartRecognition = async (data) => {
  try {
    if (!isRecognizing.value && selectedCameraId.value) {
      // 启动WebSocket流
      startWebSocketStream(selectedCameraId.value)

      // 设置识别状态
      isRecognizing.value = true

      addChatMessage('system', '✅ 人脸识别已自动启动，开始监控签到情况')

      // 发送识别开始信号到后端
      if (websocketConnection) {
        websocketConnection.send(JSON.stringify({
          action: 'start_recognition',
          data: {
            session_id: data.session_id,
            target_persons: data.target_persons || data.persons,
            timeout_seconds: data.timeout_seconds,
            camera_id: data.camera_id || selectedCameraId.value
          }
        }))
      }
    }
  } catch (error) {
    console.error('自动启动识别失败:', error)
    addChatMessage('system', '❌ 自动启动识别失败，请手动启动')
  }
}

// 点名倒计时相关
const countdownTimer = ref(null)
const remainingTime = ref(0)
const targetPersons = ref([])

// 签到统计
const attendanceStats = ref({
  totalCount: 0,
  checkedInCount: 0,
  checkedInPersons: new Set(), // 已签到人员ID集合
  targetPersons: [] // 目标人员列表
})

// 初始化签到统计
const initAttendanceStats = (persons) => {
  attendanceStats.value.totalCount = persons.length
  attendanceStats.value.checkedInCount = 0
  attendanceStats.value.checkedInPersons.clear()
  attendanceStats.value.targetPersons = persons.map(p => ({
    id: p.id,
    name: p.name,
    prisoner_number: p.prisoner_number,
    checked_in: false
  }))
  console.log(`📊 初始化签到统计: 总人数 ${persons.length}`)
}

// 更新签到统计
const updateAttendanceStats = (personId, personName) => {
  if (!attendanceStats.value.checkedInPersons.has(personId)) {
    attendanceStats.value.checkedInPersons.add(personId)
    attendanceStats.value.checkedInCount++

    // 更新目标人员状态
    const person = attendanceStats.value.targetPersons.find(p => p.id === personId)
    if (person) {
      person.checked_in = true
    }

    console.log(`📊 更新签到统计: ${personName} 已签到，当前 ${attendanceStats.value.checkedInCount}/${attendanceStats.value.totalCount}`)
  }
}

// 重置签到统计
const resetAttendanceStats = () => {
  attendanceStats.value.totalCount = 0
  attendanceStats.value.checkedInCount = 0
  attendanceStats.value.checkedInPersons.clear()
  attendanceStats.value.targetPersons = []
  console.log('📊 重置签到统计')
}

const startAttendanceCountdown = (timeoutSeconds, persons) => {
  remainingTime.value = timeoutSeconds
  targetPersons.value = persons || []

  // 初始化签到统计
  if (persons && persons.length > 0) {
    initAttendanceStats(persons)
  }

  // 清除现有计时器
  if (countdownTimer.value) {
    clearInterval(countdownTimer.value)
  }

  // 启动新计时器
  countdownTimer.value = setInterval(() => {
    remainingTime.value--

    if (remainingTime.value <= 0) {
      clearInterval(countdownTimer.value)
      countdownTimer.value = null
      addChatMessage('system', '⏰ 点名时间到，自动结束识别')

      // 自动停止识别
      if (isRecognizing.value) {
        stopRecognition()
      }
    } else if (remainingTime.value <= 10) {
      // 最后10秒提醒
      addChatMessage('system', `⏰ 倒计时: ${remainingTime.value}秒`)
    }
  }, 1000)
}

// 工具方法
const getConfidenceType = (confidence) => {
  if (confidence >= 0.8) return 'success'
  if (confidence >= 0.6) return 'warning'
  return 'danger'
}

const formatTime = (timeStr) => {
  return new Date(timeStr).toLocaleString('zh-CN')
}

const viewRecord = (record) => {
  ElMessageBox.alert(
    `姓名: ${record.person_name}\n时间: ${formatTime(record.detected_at)}\n置信度: ${(record.confidence * 100).toFixed(1)}%\n摄像头: ${record.camera_name}`,
    '识别记录详情',
    { type: 'info' }
  )
}

const exportResults = () => {
  if (attendanceRecords.value.length === 0) {
    ElMessage.warning('暂无识别记录可导出')
    return
  }

  const csvContent = [
    ['姓名', '识别时间', '置信度', '摄像头'],
    ...attendanceRecords.value.map(record => [
      record.person_name,
      formatTime(record.detected_at),
      `${(record.confidence * 100).toFixed(1)}%`,
      record.camera_name
    ])
  ].map(row => row.join(',')).join('\n')

  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = `attendance_records_${new Date().toISOString().split('T')[0]}.csv`
  link.click()

  ElMessage.success('识别记录已导出')
}

// 生命周期
onMounted(() => {
  loadAvailableCameras()
  addChatMessage('system', '欢迎使用智能点名系统！请选择摄像头开始识别。')
})

onUnmounted(() => {
  stopWebSocketStream()
})
</script>

<style lang="scss" scoped>
.smart-attendance-container {
  padding: 20px;
  background: #f8f9fa;
  min-height: calc(100vh - 60px);
}

.page-header {
  text-align: center;
  margin-bottom: 30px;
  padding: 30px;
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.page-title {
  font-size: 28px;
  font-weight: 700;
  margin: 0 0 10px 0;
  color: #2c3e50;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.page-description {
  font-size: 16px;
  margin: 0;
  color: #7f8c8d;
}

.main-content {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 24px;
  margin-bottom: 20px;
}

.camera-section, .chat-section {
  min-height: 600px;
}

.camera-card, .chat-card, .results-card {
  height: 100%;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  border: none;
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

.timeout-setting {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 6px;
  border: 1px solid #e9ecef;
}

.setting-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #495057;
  font-weight: 500;
}

.setting-control {
  display: flex;
  align-items: center;
}

.countdown-display {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px;
  background: linear-gradient(135deg, #e3f2fd 0%, #f3e5f5 100%);
  border-radius: 6px;
  border: 1px solid #bbdefb;
}

.countdown-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #1976d2;
  font-weight: 600;
}

.countdown-time {
  display: flex;
  align-items: center;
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
  margin: 20px 0;
  height: 540px;
  background: #f5f7fa;
  border-radius: 12px;
  overflow: hidden;
  position: relative;
  border: 2px solid #e4e7ed;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.camera-status {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
  border-bottom: 1px solid #e4e7ed;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

.status-indicator.active {
  color: #67c23a;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #f56c6c;
  animation: pulse 2s infinite;
}

.status-indicator.active .status-dot {
  background: #67c23a;
  animation: none;
}

@keyframes pulse {
  0% { opacity: 1; }
  50% { opacity: 0.5; }
  100% { opacity: 1; }
}

.camera-info {
  font-size: 13px;
  color: #909399;
  font-weight: 500;
}

.preview-container {
  position: relative;
  width: 100%;
  height: calc(100% - 45px);
}

.preview-image {
  width: 100%;
  height: 100%;
  object-fit: contain;
  background: #000;
}

.preview-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
  font-size: 16px;
  gap: 16px;
}

.preview-loading .el-icon {
  font-size: 32px;
  color: #409eff;
}

.preview-loading p {
  margin: 0;
  font-weight: 500;
}

.preview-loading .loading-tip {
  font-size: 14px;
  color: #c0c4cc;
  margin-top: 8px;
}

.camera-controls {
  margin-top: 20px;
  text-align: center;
}

.chat-history {
  height: 400px;
  overflow-y: auto;
  padding: 10px;
  background: #f8f9fa;
  border-radius: 8px;
  margin-bottom: 20px;
}

.message {
  display: flex;
  margin-bottom: 15px;

  &.user {
    justify-content: flex-end;

    .message-content {
      background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
      color: white;
      margin-left: 50px;
      border: 1px solid rgba(255, 255, 255, 0.2);
    }
  }

  &.ai, &.system {
    justify-content: flex-start;

    .message-content {
      background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
      color: #2c3e50;
      margin-right: 50px;
      border: 1px solid #e2e8f0;
      position: relative;
      overflow: hidden;
    }

    .message-content::before {
      content: '';
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 3px;
      background: linear-gradient(90deg, #409eff 0%, #66b1ff 100%);
    }
  }
}

.message-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 10px;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
  color: white;
  font-weight: 600;
}

.message.user .message-avatar {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  box-shadow: 0 2px 8px rgba(79, 172, 254, 0.3);
}

.message-content {
  max-width: 75%;
  padding: 16px 20px;
  border-radius: 16px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  transition: all 0.2s ease;
}

.message-content:hover {
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12);
  transform: translateY(-1px);
}

.message-text {
  margin-bottom: 5px;
  line-height: 1.4;
}

/* Markdown样式优化 */
.message.ai .message-text {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Helvetica Neue', Helvetica, Arial, sans-serif;
}

.message-text h1, .message-text h2, .message-text h3,
.message-text h4, .message-text h5, .message-text h6 {
  margin: 16px 0 8px 0;
  font-weight: 600;
  color: #2c3e50;
  line-height: 1.3;
}

.message-text h1 {
  font-size: 1.4em;
  border-bottom: 2px solid #409eff;
  padding-bottom: 4px;
}
.message-text h2 {
  font-size: 1.25em;
  color: #409eff;
}
.message-text h3 {
  font-size: 1.1em;
  color: #606266;
}

.message-text p {
  margin: 8px 0;
  line-height: 1.6;
  color: #303133;
}

.message-text ul, .message-text ol {
  margin: 8px 0;
  padding-left: 24px;
}

.message-text li {
  margin: 6px 0;
  line-height: 1.5;
  color: #303133;
}

.message-text ul li {
  list-style-type: none;
  position: relative;
}

.message-text ul li::before {
  content: "•";
  color: #409eff;
  font-weight: bold;
  position: absolute;
  left: -16px;
}

.message-text code {
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  color: #e83e8c;
  padding: 3px 6px;
  border-radius: 4px;
  font-family: 'SF Mono', Monaco, 'Cascadia Code', 'Roboto Mono', Consolas, 'Courier New', monospace;
  font-size: 0.85em;
  font-weight: 500;
  border: 1px solid #dee2e6;
}

.message-text pre {
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 12px 0;
  border: 1px solid #dee2e6;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.message-text pre code {
  background: none;
  padding: 0;
  border: none;
  color: #495057;
}

.message-text blockquote {
  border-left: 4px solid #409eff;
  margin: 12px 0;
  padding: 8px 16px;
  background: rgba(64, 158, 255, 0.05);
  border-radius: 0 4px 4px 0;
  color: #606266;
  font-style: italic;
}

.message-text strong {
  font-weight: 600;
  color: #2c3e50;
}

.message-text em {
  font-style: italic;
  color: #606266;
}

.message-text a {
  color: #409eff;
  text-decoration: none;
  font-weight: 500;
  transition: color 0.2s ease;
}

.message-text a:hover {
  color: #66b1ff;
  text-decoration: underline;
}

/* 特殊样式 */
.message-text hr {
  border: none;
  height: 1px;
  background: linear-gradient(to right, transparent, #ddd, transparent);
  margin: 16px 0;
}

/* 表格样式 */
.message-text table {
  border-collapse: collapse;
  width: 100%;
  margin: 12px 0;
  font-size: 0.9em;
}

.message-text th, .message-text td {
  border: 1px solid #ddd;
  padding: 8px 12px;
  text-align: left;
}

.message-text th {
  background-color: #f8f9fa;
  font-weight: 600;
  color: #495057;
}

/* 改善整体间距 */
.message-text > *:first-child {
  margin-top: 0;
}

.message-text > *:last-child {
  margin-bottom: 0;
}

.message-time {
  font-size: 12px;
  opacity: 0.7;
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

.results-section {
  margin-top: 20px;
}

@media (max-width: 1200px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}
</style>
