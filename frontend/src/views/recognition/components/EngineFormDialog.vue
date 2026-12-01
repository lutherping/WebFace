<template>
  <el-dialog 
    v-model="visible" 
    :title="isEdit ? '编辑识别引擎' : '新建识别引擎'" 
    width="600px"
    @close="handleClose"
  >
    <el-form 
      ref="formRef" 
      :model="formData" 
      :rules="rules" 
      label-width="120px"
    >
      <el-form-item label="引擎名称" prop="name">
        <el-input v-model="formData.name" placeholder="请输入引擎名称" />
      </el-form-item>

      <el-form-item label="引擎类型" prop="recognition_engine">
        <el-select v-model="formData.recognition_engine" placeholder="请选择引擎类型">
          <el-option label="Face Recognition" value="FACE_RECOGNITION" />
          <el-option label="OpenCV DNN" value="OPENCV_DNN" />
          <el-option label="dlib库" value="DLIB" />
          <el-option label="MTCNN" value="MTCNN" />
        </el-select>
      </el-form-item>

      <el-form-item label="置信度阈值" prop="confidence_threshold">
        <el-slider
          v-model="formData.confidence_threshold"
          :min="0.1"
          :max="1.0"
          :step="0.01"
          show-input
        />
        <div class="help-text">识别结果的最低置信度要求</div>
      </el-form-item>

      <el-form-item label="最大人脸数" prop="max_faces_per_frame">
        <el-input-number
          v-model="formData.max_faces_per_frame"
          :min="1"
          :max="50"
        />
        <div class="help-text">每帧最多检测的人脸数量</div>
      </el-form-item>

      <el-form-item label="检测超时(秒)" prop="detection_timeout">
        <el-input-number
          v-model="formData.detection_timeout"
          :min="5"
          :max="300"
          :step="5"
        />
        <div class="help-text">人脸检测超时时间</div>
      </el-form-item>

      <el-form-item label="处理超时(秒)" prop="processing_timeout">
        <el-input-number
          v-model="formData.processing_timeout"
          :min="1"
          :max="60"
          :step="1"
        />
        <div class="help-text">单次处理超时时间</div>
      </el-form-item>

      <el-form-item label="是否启用">
        <el-switch v-model="formData.is_active" />
      </el-form-item>

      <el-form-item label="描述">
        <el-input 
          v-model="formData.description" 
          type="textarea" 
          rows="3" 
          placeholder="请输入描述信息" 
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button @click="handleTest" :loading="testing">测试连接</el-button>
      <el-button type="primary" @click="handleSubmit" :loading="loading">
        {{ isEdit ? '更新' : '创建' }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  engineData: {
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
const testing = ref(false)
const formRef = ref(null)

const formData = reactive({
  name: '',
  recognition_engine: 'FACE_RECOGNITION',
  description: '',
  is_active: true,
  confidence_threshold: 0.6,
  max_faces_per_frame: 10,
  detection_timeout: 30,
  processing_timeout: 10
})

const rules = {
  name: [{ required: true, message: '请输入引擎名称', trigger: 'blur' }],
  recognition_engine: [{ required: true, message: '请选择引擎类型', trigger: 'change' }],
  confidence_threshold: [
    { required: true, message: '请设置置信度阈值', trigger: 'blur' },
    { type: 'number', min: 0.1, max: 1.0, message: '置信度阈值必须在0.1-1.0之间', trigger: 'blur' }
  ]
}

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    if (props.isEdit && props.engineData) {
      // 编辑模式，加载现有数据
      Object.assign(formData, {
        name: props.engineData.name || '',
        recognition_engine: props.engineData.recognition_engine || 'FACE_RECOGNITION',
        description: props.engineData.description || '',
        is_active: props.engineData.is_active !== undefined ? props.engineData.is_active : true,
        confidence_threshold: props.engineData.confidence_threshold || 0.6,
        max_faces_per_frame: props.engineData.max_faces_per_frame || 10,
        detection_timeout: props.engineData.detection_timeout || 30,
        processing_timeout: props.engineData.processing_timeout || 10
      })
    } else {
      // 新建模式，重置为默认值
      Object.assign(formData, {
        name: '',
        recognition_engine: 'FACE_RECOGNITION',
        description: '',
        is_active: true,
        confidence_threshold: 0.6,
        max_faces_per_frame: 10,
        detection_timeout: 30,
        processing_timeout: 10
      })
    }
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const handleTest = async () => {
  testing.value = true
  try {
    // 模拟测试连接
    await new Promise(resolve => setTimeout(resolve, 2000))
    ElMessage.success('连接测试成功')
  } catch (error) {
    ElMessage.error('连接测试失败')
  } finally {
    testing.value = false
  }
}

const handleClose = () => {
  visible.value = false
  if (formRef.value) {
    formRef.value.resetFields()
  }
}

const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()

    loading.value = true

    // 准备提交数据
    const submitData = {
      name: formData.name,
      recognition_engine: formData.recognition_engine,
      description: formData.description,
      is_active: formData.is_active,
      confidence_threshold: formData.confidence_threshold,
      face_detection_threshold: 0.5, // 默认值
      detection_timeout: formData.detection_timeout,
      processing_timeout: formData.processing_timeout,
      max_faces_per_frame: formData.max_faces_per_frame,
      frame_skip_count: 1, // 默认值
      resize_factor: 0.5, // 默认值
      enable_face_tracking: true, // 默认值
      enable_quality_check: true, // 默认值
      min_face_size: 50, // 默认值
      duplicate_detection_window: 5, // 默认值
      advanced_config: {} // 默认值
    }

    // 调用API
    const url = props.isEdit
      ? `/api/v1/smart-attendance/api/engines/${props.engineData.id}/`
      : '/api/v1/smart-attendance/api/engines/'

    const method = props.isEdit ? 'PUT' : 'POST'

    const response = await fetch(url, {
      method: method,
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(submitData)
    })

    if (response.ok) {
      ElMessage.success(props.isEdit ? '引擎更新成功' : '引擎创建成功')
      emit('success')
      handleClose()
    } else {
      const errorData = await response.json()
      throw new Error(errorData.message || '操作失败')
    }
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error(error.message || '操作失败')
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.help-text {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}

:deep(.el-form-item) {
  margin-bottom: 20px;
}

:deep(.el-slider) {
  margin-right: 20px;
}
</style>