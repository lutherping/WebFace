<template>
  <el-dialog
    v-model="visible"
    :title="isEdit ? '编辑摄像头' : '新增摄像头'"
    :width="dialogWidth"
    :fullscreen="isMobile"
    @close="handleClose"
    class="prison-dialog"
  >
    <el-form
      ref="formRef"
      :model="formData"
      :rules="rules"
      :label-width="labelWidth"
      class="prison-form"
    >
      <el-row :gutter="formGutter">
        <el-col :xs="24" :sm="24" :md="12" :lg="12" :xl="12">
          <el-form-item label="摄像头名称" prop="name">
            <el-input v-model="formData.name" placeholder="请输入摄像头名称" class="prison-input" />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="24" :md="12" :lg="12" :xl="12">
          <el-form-item label="设备类型" prop="device_type">
            <el-select v-model="formData.device_type" placeholder="请选择设备类型" @change="handleDeviceTypeChange" class="prison-select">
              <el-option label="网络摄像头" value="network" />
              <el-option label="本地摄像头" value="local" />
              <el-option label="USB摄像头" value="usb" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="formGutter">
        <el-col :xs="24" :sm="24" :md="12" :lg="12" :xl="12">
          <el-form-item label="设备编号" prop="device_id">
            <el-input v-model="formData.device_id" placeholder="请输入设备编号" class="prison-input" />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="24" :md="12" :lg="12" :xl="12" v-if="formData.device_type === 'local'">
          <el-form-item label="本地设备">
            <el-button @click="detectLocalDevices" :loading="detectingDevices" icon="Search" class="prison-btn-primary">
              检测本地设备
            </el-button>
          </el-form-item>
        </el-col>
      </el-row>

      <!-- 本地设备选择 -->
      <el-row v-if="formData.device_type === 'local'">
        <el-col :span="24">
          <el-form-item label="选择设备" prop="local_device_index">
            <el-select
              v-model="formData.local_device_index"
              placeholder="请先检测本地设备"
              @change="handleLocalDeviceSelect"
              :disabled="localDevices.length === 0"
            >
              <el-option
                v-for="(device, index) in localDevices"
                :key="index"
                :label="device.label || `摄像头 ${index + 1}`"
                :value="index"
              />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="品牌" prop="brand">
            <el-select v-model="formData.brand" placeholder="请选择品牌">
              <el-option label="海康威视" value="HIKVISION" />
              <el-option label="大华" value="DAHUA" />
              <el-option label="宇视" value="UNIVIEW" />
              <el-option label="天地伟业" value="TIANDY" />
              <el-option label="其他" value="OTHER" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="型号" prop="model">
            <el-input v-model="formData.model" placeholder="请输入型号" />
          </el-form-item>
        </el-col>
      </el-row>

      <!-- 网络摄像头配置 -->
      <template v-if="formData.device_type === 'network'">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="IP地址" prop="ip_address">
              <el-input v-model="formData.ip_address" placeholder="请输入IP地址" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="端口号" prop="port">
              <el-input-number v-model="formData.port" :min="1" :max="65535" :controls="false" placeholder="请输入端口号" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="用户名" prop="username">
              <el-input v-model="formData.username" placeholder="请输入用户名" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="密码" prop="password">
              <el-input v-model="formData.password" type="password" placeholder="请输入密码" show-password />
            </el-form-item>
          </el-col>
        </el-row>
      </template>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="分辨率" prop="resolution">
            <el-select v-model="formData.resolution" placeholder="请选择分辨率">
              <el-option label="8K" value="8K" />
              <el-option label="4K" value="4K" />
              <el-option label="1080P" value="1080P" />
              <el-option label="720P" value="720P" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="帧率" prop="fps">
            <el-input-number v-model="formData.fps" :min="1" :max="60" :controls="false" placeholder="请输入帧率" />
          </el-form-item>
        </el-col>
      </el-row>

      <!-- 流地址配置 -->
      <el-form-item v-if="formData.device_type === 'network'" label="RTSP地址" prop="rtsp_url">
        <el-input v-model="formData.rtsp_url" placeholder="rtsp://ip:port/stream">
          <template #append>
            <el-button @click="generateRtspUrl">生成</el-button>
          </template>
        </el-input>
      </el-form-item>

      <el-form-item v-else-if="formData.device_type === 'local'" label="设备路径" prop="device_path">
        <el-input v-model="formData.device_path" placeholder="请先选择本地设备" readonly>
          <template #prepend>本地设备</template>
        </el-input>
        <div v-if="!formData.device_path" style="color: #909399; font-size: 12px; margin-top: 4px;">
          请先检测并选择本地设备
        </div>
      </el-form-item>

      <el-form-item v-else-if="formData.device_type === 'usb'" label="USB设备" prop="usb_device_id">
        <el-input v-model="formData.usb_device_id" placeholder="USB设备ID或索引">
          <template #prepend>USB</template>
        </el-input>
      </el-form-item>

      <el-form-item label="监控区域" prop="monitor_area">
        <el-select v-model="formData.monitor_area" placeholder="请选择监控区域">
          <el-option 
            v-for="area in monitorAreas" 
            :key="area.id" 
            :label="area.name" 
            :value="area.id" 
          />
        </el-select>
      </el-form-item>

      <!-- 摄像头预览 -->
      <el-form-item v-if="isEdit && props.cameraData?.id" label="实时预览">
        <div class="camera-preview-container">
          <div class="preview-area">
            <div class="preview-image-container">
              <img
                v-if="previewImage"
                :src="previewImage"
                alt="摄像头预览"
                class="preview-image"
              />
              <div v-else class="no-preview">
                <el-icon class="preview-icon"><VideoCamera /></el-icon>
                <span>{{ previewLoading ? '加载中...' : '点击开始预览' }}</span>
              </div>
            </div>
            <div class="preview-controls">
              <el-button-group>
                <el-button
                  :type="isPreviewActive ? 'danger' : 'primary'"
                  :icon="isPreviewActive ? 'VideoPause' : 'VideoPlay'"
                  :loading="previewLoading"
                  @click="togglePreview"
                >
                  {{ isPreviewActive ? '停止预览' : '开始预览' }}
                </el-button>
                <el-button
                  icon="Refresh"
                  :disabled="!isPreviewActive"
                  @click="refreshPreview"
                >
                  刷新
                </el-button>
              </el-button-group>
            </div>
          </div>
        </div>
      </el-form-item>

      <!-- 本地摄像头设备信息 -->
      <el-form-item v-if="formData.device_type === 'local' && localDevices.length > 0" label="设备信息">
        <div class="device-info">
          <el-descriptions :column="1" size="small" border>
            <el-descriptions-item label="设备数量">{{ localDevices.length }} 个</el-descriptions-item>
            <el-descriptions-item label="当前选择" v-if="formData.local_device_index !== null">
              {{ localDevices[formData.local_device_index]?.label || '未知设备' }}
            </el-descriptions-item>
            <el-descriptions-item label="设备ID" v-if="formData.local_device_index !== null">
              {{ localDevices[formData.local_device_index]?.deviceId?.substring(0, 16) || '无' }}...
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-form-item>

      <el-form-item label="描述">
        <el-input
          v-model="formData.description"
          type="textarea"
          :rows="3"
          placeholder="请输入描述信息"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button type="primary" @click="handleSubmit" :loading="loading">
        {{ isEdit ? '更新' : '创建' }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, onMounted, nextTick, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { VideoCamera, InfoFilled } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  cameraData: {
    type: Object,
    default: () => ({})
  },
  isEdit: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'success'])

const visible = ref(false)
const loading = ref(false)
const formRef = ref(null)
const monitorAreas = ref([])
const detectingDevices = ref(false)
const localDevices = ref([])

// 预览相关状态
const previewImage = ref('')
const previewLoading = ref(false)
const isPreviewActive = ref(false)
const previewInterval = ref(null)

// 响应式布局计算属性
const isMobile = computed(() => {
  if (typeof window !== 'undefined') {
    return window.innerWidth < 768
  }
  return false
})

const dialogWidth = computed(() => {
  if (typeof window !== 'undefined') {
    const width = window.innerWidth
    if (width < 768) return '95%'
    if (width < 1024) return '90%'
    if (width < 1200) return '80%'
    return '800px'
  }
  return '800px'
})

const labelWidth = computed(() => {
  if (typeof window !== 'undefined') {
    const width = window.innerWidth
    if (width < 768) return '100px'
    return '120px'
  }
  return '120px'
})

const formGutter = computed(() => {
  if (typeof window !== 'undefined') {
    const width = window.innerWidth
    if (width < 768) return 12
    return 20
  }
  return 20
})

const formData = reactive({
  name: '',
  device_id: '',
  device_type: 'network',
  brand: 'HIKVISION',
  model: '',
  ip_address: '',
  port: 554,
  username: 'admin',
  password: 'admin123',
  rtsp_url: '',
  device_path: '',
  usb_device_id: '',
  local_device_index: null,
  monitor_area: null,
  resolution: '1080P',
  fps: 25,
  description: ''
})

const rules = reactive({
  name: [{ required: true, message: '请输入摄像头名称', trigger: 'blur' }],
  device_id: [{ required: true, message: '请输入设备编号', trigger: 'blur' }],
  device_type: [{ required: true, message: '请选择设备类型', trigger: 'change' }],
  brand: [{ required: true, message: '请选择品牌', trigger: 'change' }],
  model: [{ required: true, message: '请输入型号', trigger: 'blur' }],
  monitor_area: [{ required: true, message: '请选择监控区域', trigger: 'change' }],
  resolution: [{ required: true, message: '请选择分辨率', trigger: 'change' }],
  fps: [{ required: true, message: '请输入帧率', trigger: 'change' }]
})

// 设备类型变化处理
const handleDeviceTypeChange = (type) => {
  // 如果没有传递type参数，使用当前formData中的值
  const deviceType = type || formData.device_type

  // 只清空设备类型相关的字段，保留用户填写的基本信息
  if (deviceType !== 'network') {
    formData.ip_address = ''
    formData.port = 554
    formData.username = 'admin'
    formData.password = 'admin123'
    formData.rtsp_url = ''
  }

  if (deviceType !== 'local') {
    formData.device_path = ''
    formData.local_device_index = null
    localDevices.value = []
  }

  if (deviceType !== 'usb') {
    formData.usb_device_id = ''
  }

  // 检查浏览器兼容性
  if (deviceType === 'local' && !navigator.mediaDevices) {
    ElMessage.error('您的浏览器不支持本地摄像头功能，请使用现代浏览器')
  }

  // 根据设备类型设置默认品牌（只在品牌为空或默认值时设置）
  if (deviceType === 'local' || deviceType === 'usb') {
    if (!formData.brand || formData.brand === 'HIKVISION') {
      formData.brand = 'OTHER'
    }
  } else {
    if (!formData.brand || formData.brand === 'OTHER') {
      formData.brand = 'HIKVISION'
    }
  }

  // 更新验证规则
  updateValidationRules(deviceType)
}

// 更新验证规则
const updateValidationRules = (deviceType) => {
  // 清除所有动态规则
  delete rules.ip_address
  delete rules.port
  delete rules.username
  delete rules.password
  delete rules.rtsp_url
  delete rules.device_path
  delete rules.usb_device_id
  delete rules.local_device_index

  if (deviceType === 'network') {
    rules.ip_address = [{ required: true, message: '请输入IP地址', trigger: 'blur' }]
    rules.port = [{ required: true, type: 'number', message: '请输入端口号', trigger: 'change' }]
    rules.username = [{ required: true, message: '请输入用户名', trigger: 'blur' }]
    rules.password = [{ required: true, message: '请输入密码', trigger: 'blur' }]
    rules.rtsp_url = [{ required: true, message: '请输入RTSP地址', trigger: 'blur' }]
  } else if (deviceType === 'local') {
    rules.device_path = [{ required: true, message: '请检测并选择本地设备', trigger: 'change' }]
    // local_device_index 不是必填的，因为可以手动输入设备路径
  } else if (deviceType === 'usb') {
    rules.usb_device_id = [{ required: true, message: '请输入USB设备ID', trigger: 'blur' }]
  }
}

// 检测本地摄像头设备
const detectLocalDevices = async () => {
  detectingDevices.value = true
  try {
    // 检查浏览器支持
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      ElMessage.error('您的浏览器不支持摄像头功能，请使用现代浏览器')
      return
    }

    // 首先请求摄像头权限
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true })
      stream.getTracks().forEach(track => track.stop()) // 立即停止流
    } catch (permissionError) {
      console.error('权限错误:', permissionError)
      ElMessage.error('需要摄像头权限才能检测设备，请允许访问摄像头')
      return
    }

    // 使用 MediaDevices API 检测本地摄像头
    const devices = await navigator.mediaDevices.enumerateDevices()
    const videoDevices = devices.filter(device => device.kind === 'videoinput')

    console.log('检测到的视频设备:', videoDevices)

    if (videoDevices.length === 0) {
      ElMessage.warning('未检测到本地摄像头设备')
      localDevices.value = []
      formData.local_device_index = null
      return
    }

    localDevices.value = videoDevices.map((device, index) => ({
      deviceId: device.deviceId,
      label: device.label || `摄像头 ${index + 1}`,
      index: index
    }))

    console.log('处理后的设备列表:', localDevices.value)

    // 自动选择第一个设备
    if (localDevices.value.length > 0) {
      formData.local_device_index = 0
      formData.device_path = `/dev/video${formData.local_device_index}`
      handleLocalDeviceSelect(0)
    }

    ElMessage.success(`检测到 ${videoDevices.length} 个本地摄像头设备，已自动选择第一个`)
  } catch (error) {
    console.error('检测本地设备失败:', error)
    ElMessage.error('检测本地设备失败，请确保浏览器支持摄像头访问')
    localDevices.value = []
    formData.local_device_index = null
  } finally {
    detectingDevices.value = false
  }
}

// 选择本地设备
const handleLocalDeviceSelect = (index) => {
  console.log('选择设备索引:', index)

  if (index === null || index === undefined) {
    formData.device_path = ''
    formData.local_device_index = null
    return
  }

  if (localDevices.value[index]) {
    const device = localDevices.value[index]
    formData.local_device_index = index
    formData.device_path = `/dev/video${index}`

    // 如果名称为空，自动填充设备标签
    if (!formData.name) {
      formData.name = device.label || `摄像头${index + 1}`
    }

    // 如果设备编号为空，自动填充设备ID的前8位
    if (!formData.device_id) {
      formData.device_id = device.deviceId.substring(0, 8) || `LOCAL_${index}`
    }

    console.log(`已选择设备: ${device.label || `摄像头${index + 1}`}, 索引: ${index}`)
  } else {
    ElMessage.error('选择的设备不存在')
    formData.device_path = ''
    formData.local_device_index = null
  }
}





// 生成RTSP地址
const generateRtspUrl = () => {
  const { ip_address, port, username, password } = formData
  if (ip_address && port) {
    formData.rtsp_url = `rtsp://${username}:${password}@${ip_address}:${port}/stream1`
  } else {
    ElMessage.warning('请先填写IP地址和端口')
  }
}

// 加载监控区域列表
const loadMonitorAreas = async () => {
  try {
    const response = await fetch('/api/v1/cameras/monitor-areas/', {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'include',  // 包含cookie
    })
    if (response.ok) {
      const data = await response.json()
      monitorAreas.value = data.results || data || []

      // 如果只有一个监控区域，自动选择
      if (monitorAreas.value.length === 1) {
        formData.monitor_area = monitorAreas.value[0].id
      }
    }
  } catch (error) {
    console.error('加载监控区域失败:', error)
    ElMessage.error('加载监控区域失败')
  }
}

// 预览相关方法
const togglePreview = () => {
  if (isPreviewActive.value) {
    stopPreview()
  } else {
    startPreview()
  }
}

const startPreview = async () => {
  if (!props.cameraData?.id) {
    ElMessage.error('无法预览：摄像头ID不存在')
    return
  }

  previewLoading.value = true
  try {
    const response = await fetch(`/api/v1/cameras/cameras/${props.cameraData.id}/frame/`)

    if (response.ok) {
      const data = await response.json()
      if (data.success && data.image) {
        previewImage.value = data.image
        isPreviewActive.value = true

        // 开始定时刷新预览 - 更高频率，更流畅
        previewInterval.value = setInterval(async () => {
          try {
            const refreshResponse = await fetch(`/api/v1/cameras/cameras/${props.cameraData.id}/frame/`)
            if (refreshResponse.ok) {
              const refreshData = await refreshResponse.json()
              if (refreshData.success && refreshData.image) {
                previewImage.value = refreshData.image
              } else if (!refreshData.success) {
                // 如果获取失败，停止预览并显示错误
                console.error('预览刷新失败:', refreshData.error)
                stopPreview()
                ElMessage.error(`预览中断: ${refreshData.error}`)
              }
            } else {
              // HTTP错误，停止预览
              console.error('预览刷新HTTP错误:', refreshResponse.status)
              stopPreview()
              ElMessage.error('预览中断: 网络连接失败')
            }
          } catch (error) {
            console.error('刷新预览失败:', error)
            // 网络错误，停止预览
            stopPreview()
            ElMessage.error('预览中断: 网络错误')
          }
        }, 1000) // 每1秒刷新一次

        ElMessage.success('预览已启动')
      } else {
        throw new Error(data.error || '获取图像失败')
      }
    } else {
      // 处理HTTP错误
      const errorData = await response.json().catch(() => ({}))
      const errorMessage = errorData.error || `HTTP ${response.status}: 请求失败`
      const errorType = errorData.error_type || 'unknown'

      let userMessage = errorMessage
      if (errorType === 'network_error') {
        userMessage = '网络连接失败，请检查摄像头IP地址和网络连接'
      } else if (errorType === 'stream_error') {
        userMessage = '无法获取视频流，请检查RTSP地址和认证信息'
      } else if (errorType === 'connection_error') {
        userMessage = '连接摄像头失败，设备可能离线或网络不稳定'
      }

      throw new Error(userMessage)
    }
  } catch (error) {
    console.error('启动预览失败:', error)
    ElMessage.error(`启动预览失败: ${error.message}`)
  } finally {
    previewLoading.value = false
  }
}

const stopPreview = () => {
  isPreviewActive.value = false
  if (previewInterval.value) {
    clearInterval(previewInterval.value)
    previewInterval.value = null
  }
  ElMessage.success('预览已停止')
}

const refreshPreview = async () => {
  if (!props.cameraData?.id || !isPreviewActive.value) return

  try {
    const response = await fetch(`/api/v1/cameras/cameras/${props.cameraData.id}/frame/`)
    if (response.ok) {
      const data = await response.json()
      if (data.success && data.image) {
        previewImage.value = data.image
        ElMessage.success('预览已刷新')
      }
    }
  } catch (error) {
    console.error('刷新预览失败:', error)
    ElMessage.error('刷新预览失败')
  }
}

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    if (props.isEdit && props.cameraData) {
      // 正确处理编辑模式下的数据初始化
      Object.assign(formData, {
        ...props.cameraData,
        monitor_area: typeof props.cameraData.monitor_area === 'object' ? props.cameraData.monitor_area.id : props.cameraData.monitor_area,
        port: props.cameraData.port || 554,
        local_device_index: props.cameraData.local_device_index
      })
    }
    loadMonitorAreas()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
  if (!val) {
    resetForm()
  }
})

// 监听设备类型变化 - 移除watch避免无限循环，改用直接事件处理

const resetForm = () => {
  if (formRef.value) {
    formRef.value.resetFields()
    Object.assign(formData, {
      name: '',
      device_id: '',
      device_type: 'network',
      brand: 'HIKVISION',
      model: '',
      ip_address: '',
      port: 554,
      username: 'admin',
      password: 'admin123',
      rtsp_url: '',
      device_path: '',
      usb_device_id: '',
      local_device_index: null,
      monitor_area: null,
      resolution: '1080P',
      fps: 25,
      description: ''
    })
  }

  // 重置本地设备相关状态
  localDevices.value = []

  // 重置验证规则
  updateValidationRules('network')
}

const handleClose = () => {
  // 停止预览
  stopPreview()
  visible.value = false
  resetForm()
}

const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    loading.value = true

    // 简化验证 - 只检查必填字段
    if (!formData.name || !formData.device_id || !formData.model || !formData.monitor_area) {
      throw new Error('请填写所有必填字段')
    }

    if (formData.device_type === 'local' && !formData.device_path) {
      throw new Error('本地摄像头必须填写设备路径，请先检测本地设备')
    }

    const apiUrl = '/api/v1/cameras/cameras/' + (props.isEdit ? `${props.cameraData.id}/` : '')
    const method = props.isEdit ? 'PUT' : 'POST'

    // 准备提交数据 - 根据设备类型只发送相关字段
    const submitData = {
      name: String(formData.name || '').trim(),
      device_id: String(formData.device_id || '').trim(),
      device_type: formData.device_type || 'local',
      brand: formData.brand || 'OTHER',
      model: String(formData.model || '').trim(),
      monitor_area: parseInt(formData.monitor_area) || null,
      resolution: formData.resolution || '1080P',
      fps: parseInt(formData.fps) || 25,
      description: String(formData.description || '').trim()
    }

    // 根据设备类型添加特定字段
    if (formData.device_type === 'network') {
      submitData.ip_address = String(formData.ip_address || '').trim()
      submitData.port = parseInt(formData.port) || 554
      submitData.username = String(formData.username || '').trim()
      submitData.password = String(formData.password || '')
      submitData.rtsp_url = String(formData.rtsp_url || '').trim()
    } else if (formData.device_type === 'local') {
      submitData.device_path = String(formData.device_path || '').trim()
      if (formData.local_device_index !== null && formData.local_device_index !== undefined) {
        submitData.local_device_index = parseInt(formData.local_device_index)
      }
    } else if (formData.device_type === 'usb') {
      submitData.usb_device_id = String(formData.usb_device_id || '').trim()
    }

    console.log('提交数据:', submitData)

    const response = await fetch(apiUrl, {
      method: method,
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(submitData)
    })

    if (!response.ok) {
      let errorData
      try {
        errorData = await response.json()
      } catch (e) {
        throw new Error(`HTTP ${response.status}: 服务器响应格式错误`)
      }

      console.error('API错误响应:', errorData)
      console.error('提交的数据:', submitData)

      // 处理字段验证错误
      if (errorData.non_field_errors) {
        throw new Error(errorData.non_field_errors[0])
      }

      // 处理具体字段错误
      if (typeof errorData === 'object' && !errorData.detail && !errorData.message) {
        const fieldErrors = []
        for (const [field, errors] of Object.entries(errorData)) {
          if (Array.isArray(errors)) {
            fieldErrors.push(`${field}: ${errors.join(', ')}`)
          } else {
            fieldErrors.push(`${field}: ${errors}`)
          }
        }
        if (fieldErrors.length > 0) {
          throw new Error(`验证失败: ${fieldErrors.join('; ')}`)
        }
      }

      throw new Error(errorData.detail || errorData.message || `HTTP ${response.status}: 操作失败`)
    }

    const data = await response.json()

    // 保存成功后进行连接测试（网络摄像头和本地摄像头）
    if ((formData.device_type === 'network' || formData.device_type === 'local') && data.id) {
      ElMessage.success(props.isEdit ? '摄像头更新成功' : '摄像头创建成功')

      // 进行连接测试
      try {
        const deviceTypeName = formData.device_type === 'network' ? '网络摄像头' : '本地摄像头'
        ElMessage.info(`正在测试${deviceTypeName}连接...`)

        // 根据设备类型选择不同的测试API
        const testUrl = formData.device_type === 'network'
          ? `/api/v1/cameras/cameras/${data.id}/test-network/`
          : `/api/v1/cameras/cameras/${data.id}/test-local/`

        const testResponse = await fetch(testUrl, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          credentials: 'include'
        })

        const testResult = await testResponse.json()

        if (testResult.success) {
          let successMessage = `${deviceTypeName}连接测试成功: ${testResult.message}`
          if (testResult.details) {
            if (formData.device_type === 'network' && testResult.details.connection_time) {
              successMessage += ` (耗时: ${testResult.details.connection_time.toFixed(2)}秒)`
            } else if (formData.device_type === 'local' && testResult.details.device_identifier) {
              successMessage += ` (设备: ${testResult.details.device_identifier})`
            }
          }
          ElMessage.success(successMessage)
        } else {
          // 连接测试失败，但摄像头已保存
          const errorType = testResult.error_type || 'unknown'
          let warningMessage = `摄像头已保存，但${deviceTypeName}连接测试失败: ${testResult.error}`

          // 根据设备类型和错误类型给出具体建议
          if (formData.device_type === 'network') {
            if (errorType === 'network_error') {
              warningMessage += '\n建议检查: IP地址、端口号、网络连接'
            } else if (errorType === 'auth_error') {
              warningMessage += '\n建议检查: 用户名、密码'
            } else if (errorType === 'stream_error') {
              warningMessage += '\n建议检查: RTSP地址格式、摄像头是否支持RTSP'
            } else if (errorType === 'config_error') {
              warningMessage += '\n建议检查: RTSP地址配置'
            }
          } else if (formData.device_type === 'local') {
            if (errorType === 'device_error') {
              warningMessage += '\n建议检查: 摄像头是否连接、设备权限、设备索引'
            } else if (errorType === 'opencv_error') {
              warningMessage += '\n系统错误: OpenCV不可用'
            }

            // 显示测试详情
            if (testResult.details && testResult.details.test_results) {
              warningMessage += '\n测试详情:'
              testResult.details.test_results.forEach(result => {
                warningMessage += `\n  设备${result.index}: ${result.status}`
              })
            }
          }

          ElMessage.warning(warningMessage)
        }
      } catch (testError) {
        console.error('连接测试失败:', testError)
        ElMessage.warning(`摄像头已保存，但${deviceTypeName}连接测试失败，请稍后在设备列表中手动测试`)
      }
    } else {
      ElMessage.success(props.isEdit ? '摄像头更新成功' : '摄像头创建成功')
    }

    emit('success')
    handleClose()
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error(error.message || '操作失败，请检查表单数据是否正确')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (visible.value) {
    loadMonitorAreas()
  }

  // 检查浏览器兼容性
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    console.warn('浏览器不支持MediaDevices API')
  }
})
</script>

<style lang="scss" scoped>
// 使用白色背景，与人员管理界面保持一致
:deep(.el-dialog) {
  background: #ffffff !important;
  border: 1px solid #dcdfe6 !important;
  border-radius: 8px !important;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1) !important;
}

:deep(.el-dialog__header) {
  background: #ffffff !important;
  border-bottom: 1px solid #ebeef5 !important;
  padding: 20px 24px !important;

  .el-dialog__title {
    color: #303133 !important;
    font-weight: 600 !important;
    font-size: 18px !important;
  }

  .el-dialog__headerbtn {
    .el-dialog__close {
      color: #909399 !important;
      font-size: 18px !important;

      &:hover {
        color: #409eff !important;
      }
    }
  }
}

:deep(.el-dialog__body) {
  padding: 24px !important;
  background: #ffffff !important;
}

:deep(.el-dialog__footer) {
  background: #ffffff !important;
  border-top: 1px solid #ebeef5 !important;
  padding: 16px 24px !important;
}

// 使用标准白色背景表单样式
.prison-form {
  .el-form-item {
    margin-bottom: 20px;

    :deep(.el-form-item__label) {
      color: #606266 !important;
      font-weight: 500 !important;
      font-size: 14px !important;
    }

    :deep(.el-form-item__error) {
      color: #f56c6c !important;
      font-size: 12px !important;
    }
  }

  // 标准输入框样式
  :deep(.el-input__wrapper) {
    background: #ffffff !important;
    border: 1px solid #dcdfe6 !important;
    border-radius: 4px !important;
    box-shadow: none !important;

    .el-input__inner {
      color: #606266 !important;
      background: #ffffff !important;

      &::placeholder {
        color: #c0c4cc !important;
      }
    }

    &:hover {
      border-color: #c0c4cc !important;
      box-shadow: none !important;
    }

    &.is-focus {
      border-color: #409eff !important;
      box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2) !important;
    }
  }

  // 标准选择框样式
  :deep(.el-select) {
    width: 100%;

    .el-select__wrapper {
      background: #ffffff !important;
      border: 1px solid #dcdfe6 !important;
      border-radius: 4px !important;
      box-shadow: none !important;

      .el-select__selected-item {
        color: #606266 !important;
      }

      .el-select__placeholder {
        color: #c0c4cc !important;
      }

      .el-select__suffix {
        color: #c0c4cc !important;
      }

      &:hover {
        border-color: #c0c4cc !important;
        box-shadow: none !important;
      }

      &.is-focus {
        border-color: #409eff !important;
        box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2) !important;
      }
    }
  }

  // 标准按钮样式
  :deep(.el-button) {
    border-radius: 4px !important;
    font-weight: 500 !important;

    &.el-button--primary {
      background: #409eff !important;
      border: 1px solid #409eff !important;
      color: #ffffff !important;

      &:hover {
        background: #66b1ff !important;
        border-color: #66b1ff !important;
      }
    }

    &.el-button--default {
      background: #ffffff !important;
      border: 1px solid #dcdfe6 !important;
      color: #606266 !important;

      &:hover {
        background: #ecf5ff !important;
        border-color: #c6e2ff !important;
        color: #409eff !important;
      }
    }

    &.el-button--danger {
      background: #f56c6c !important;
      border: 1px solid #f56c6c !important;
      color: #ffffff !important;

      &:hover {
        background: #f78989 !important;
        border-color: #f78989 !important;
      }
    }
  }
}

// 标准数字输入框样式
:deep(.el-input-number) {
  width: 100% !important;

  .el-input-number__wrapper {
    background: #ffffff !important;
    border: 1px solid #dcdfe6 !important;
    border-radius: 4px !important;
    box-shadow: none !important;

    .el-input__inner {
      color: #606266 !important;
      background: #ffffff !important;
    }

    .el-input-number__decrease,
    .el-input-number__increase {
      background: #f5f7fa !important;
      border-color: #dcdfe6 !important;
      color: #606266 !important;

      &:hover {
        background: #409eff !important;
        color: #ffffff !important;
      }
    }

    &:hover {
      border-color: #c0c4cc !important;
      box-shadow: none !important;
    }

    &.is-focus {
      border-color: #409eff !important;
      box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2) !important;
    }
  }
}

// 标准文本域样式
:deep(.el-textarea) {
  .el-textarea__inner {
    background: #ffffff !important;
    border: 1px solid #dcdfe6 !important;
    border-radius: 4px !important;
    color: #606266 !important;
    box-shadow: none !important;

    &::placeholder {
      color: #c0c4cc !important;
    }

    &:hover {
      border-color: #c0c4cc !important;
      box-shadow: none !important;
    }

    &:focus {
      border-color: #409eff !important;
      box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2) !important;
    }
  }
}

.camera-preview-container {
  .preview-area {
    border: 1px solid #dcdfe6;
    border-radius: 8px;
    overflow: hidden;
    background: #f5f7fa;
  }

  .preview-image-container {
    width: 100%;
    height: 240px;
    background: #000000;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;

    .preview-image {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
    }

    .no-preview {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      color: #909399;
      font-size: 14px;

      .preview-icon {
        font-size: 48px;
        margin-bottom: 12px;
        color: #c0c4cc;
      }
    }

    // 移动端适配
    @media (max-width: 768px) {
      height: 180px;

      .no-preview {
        .preview-icon {
          font-size: 36px;
        }
      }
    }
  }

  .preview-controls {
    padding: 12px;
    background: #ffffff;
    border-top: 1px solid #ebeef5;
    display: flex;
    justify-content: center;
    gap: 8px;
  }
}

.device-info {
  .el-descriptions {
    margin-bottom: 8px;

    :deep(.el-descriptions__header) {
      .el-descriptions__title {
        color: #303133;
        font-weight: 600;
      }
    }

    :deep(.el-descriptions__body) {
      .el-descriptions__table {
        .el-descriptions__cell {
          border-color: #ebeef5;

          .el-descriptions__label {
            color: #909399;
            background: #f5f7fa;
          }

          .el-descriptions__content {
            color: #606266;
            background: #ffffff;
          }
        }
      }
    }
  }
}

// 移动端适配
@media (max-width: 768px) {
  .prison-form {
    .el-form-item {
      margin-bottom: 16px;

      :deep(.el-form-item__label) {
        font-size: 13px !important;
      }
    }
  }

  .camera-preview-container {
    .preview-controls {
      flex-direction: column;
      gap: 8px;

      .el-button-group {
        display: flex;
        flex-direction: column;
        gap: 8px;

        .el-button {
          width: 100%;
        }
      }
    }
  }
}
</style>