<template>
  <el-dialog 
    v-model="visible" 
    title="摄像头配置" 
    width="700px"
    @close="handleClose"
  >
    <el-form 
      ref="formRef" 
      :model="configData" 
      :rules="rules" 
      label-width="120px"
    >
      <el-card class="config-section" header="基础配置">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="分辨率" prop="resolution">
              <el-select v-model="configData.resolution" placeholder="请选择分辨率">
                <el-option label="1920x1080" value="1920x1080" />
                <el-option label="1280x720" value="1280x720" />
                <el-option label="640x480" value="640x480" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="帧率" prop="fps">
              <el-select v-model="configData.fps" placeholder="请选择帧率">
                <el-option label="30 FPS" :value="30" />
                <el-option label="25 FPS" :value="25" />
                <el-option label="15 FPS" :value="15" />
                <el-option label="10 FPS" :value="10" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="编码格式">
              <el-select v-model="configData.codec" placeholder="请选择编码格式">
                <el-option label="H.264" value="h264" />
                <el-option label="H.265" value="h265" />
                <el-option label="MJPEG" value="mjpeg" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="码率 (kbps)">
              <el-input-number 
                v-model="configData.bitrate" 
                :min="500" 
                :max="10000" 
                :step="100" 
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-card>

      <el-card class="config-section" header="识别配置">
        <el-form-item label="启用人脸识别">
          <el-switch v-model="configData.enable_face_recognition" />
        </el-form-item>

        <template v-if="configData.enable_face_recognition">
          <el-form-item label="识别引擎">
            <el-select v-model="configData.recognition_engine" placeholder="请选择识别引擎">
              <el-option 
                v-for="engine in availableEngines" 
                :key="engine.id"
                :label="engine.name" 
                :value="engine.id" 
              />
            </el-select>
          </el-form-item>

          <el-form-item label="识别阈值">
            <el-slider 
              v-model="configData.recognition_threshold" 
              :min="0.3" 
              :max="1.0" 
              :step="0.01" 
              show-input 
            />
          </el-form-item>

          <el-form-item label="检测间隔 (秒)">
            <el-input-number 
              v-model="configData.detection_interval" 
              :min="1" 
              :max="60" 
            />
          </el-form-item>
        </template>
      </el-card>

      <el-card class="config-section" header="存储配置">
        <el-form-item label="启用录制">
          <el-switch v-model="configData.enable_recording" />
        </el-form-item>

        <template v-if="configData.enable_recording">
          <el-form-item label="录制模式">
            <el-radio-group v-model="configData.recording_mode">
              <el-radio label="continuous">连续录制</el-radio>
              <el-radio label="motion">动态录制</el-radio>
              <el-radio label="schedule">定时录制</el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item label="保存天数">
            <el-input-number 
              v-model="configData.retention_days" 
              :min="1" 
              :max="365" 
            />
          </el-form-item>
        </template>
      </el-card>

      <el-card class="config-section" header="报警配置">
        <el-form-item label="启用报警">
          <el-switch v-model="configData.enable_alarm" />
        </el-form-item>

        <template v-if="configData.enable_alarm">
          <el-form-item label="报警条件">
            <el-checkbox-group v-model="configData.alarm_conditions">
              <el-checkbox label="unknown_person">陌生人检测</el-checkbox>
              <el-checkbox label="motion_detection">动态检测</el-checkbox>
              <el-checkbox label="area_intrusion">区域入侵</el-checkbox>
            </el-checkbox-group>
          </el-form-item>

          <el-form-item label="报警通知">
            <el-checkbox-group v-model="configData.alarm_notifications">
              <el-checkbox label="email">邮件通知</el-checkbox>
              <el-checkbox label="sms">短信通知</el-checkbox>
              <el-checkbox label="webhook">Webhook</el-checkbox>
            </el-checkbox-group>
          </el-form-item>
        </template>
      </el-card>
    </el-form>

    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button @click="handleTest" :loading="testing">测试配置</el-button>
      <el-button type="primary" @click="handleSave" :loading="saving">
        保存配置
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  cameraData: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:modelValue', 'success'])

const visible = ref(false)
const formRef = ref(null)
const saving = ref(false)
const testing = ref(false)
const availableEngines = ref([])

const configData = reactive({
  resolution: '1920x1080',
  fps: 30,
  codec: 'h264',
  bitrate: 2000,
  enable_face_recognition: true,
  recognition_engine: '',
  recognition_threshold: 0.8,
  detection_interval: 5,
  enable_recording: false,
  recording_mode: 'continuous',
  retention_days: 30,
  enable_alarm: false,
  alarm_conditions: [],
  alarm_notifications: []
})

const rules = {
  resolution: [{ required: true, message: '请选择分辨率', trigger: 'change' }],
  fps: [{ required: true, message: '请选择帧率', trigger: 'change' }]
}

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    loadCameraConfig()
    loadAvailableEngines()
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const loadCameraConfig = async () => {
  if (props.cameraData?.config) {
    Object.assign(configData, props.cameraData.config)
  }
}

const loadAvailableEngines = async () => {
  // 模拟加载可用的识别引擎
  availableEngines.value = [
    { id: '1', name: 'Face Recognition Engine' },
    { id: '2', name: 'OpenCV Engine' },
    { id: '3', name: 'DeepFace Engine' }
  ]
}

const handleTest = async () => {
  testing.value = true
  try {
    // 模拟测试配置
    await new Promise(resolve => setTimeout(resolve, 2000))
    ElMessage.success('配置测试通过')
  } catch (error) {
    ElMessage.error('配置测试失败')
  } finally {
    testing.value = false
  }
}

const handleSave = async () => {
  if (!formRef.value) return
  
  try {
    await formRef.value.validate()
    saving.value = true
    
    // 这里添加实际的API调用
    // await saveCameraConfigAPI(props.cameraData.id, configData)
    
    ElMessage.success('配置保存成功')
    emit('success')
    handleClose()
  } catch (error) {
    console.error('配置保存失败:', error)
    ElMessage.error('配置保存失败')
  } finally {
    saving.value = false
  }
}

const handleClose = () => {
  visible.value = false
}
</script>

<style scoped>
.config-section {
  margin-bottom: 20px;
}

.config-section:last-child {
  margin-bottom: 0;
}
</style> 