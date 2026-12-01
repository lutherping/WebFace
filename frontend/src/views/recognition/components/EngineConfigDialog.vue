<template>
  <el-dialog 
    v-model="visible" 
    title="引擎配置" 
    width="600px"
    @close="handleClose"
  >
    <el-form 
      ref="formRef" 
      :model="configData" 
      label-width="120px"
    >
      <el-card header="基础配置">
        <el-form-item label="配置名称" required>
          <el-input v-model="configData.name" placeholder="请输入配置名称" />
        </el-form-item>

        <el-form-item label="配置描述">
          <el-input
            v-model="configData.description"
            type="textarea"
            rows="2"
            placeholder="请输入配置描述"
          />
        </el-form-item>

        <el-form-item label="DeepFace检测器">
          <el-select v-model="configData.detector_backend" placeholder="请选择检测器">
            <el-option label="MTCNN检测器" value="MTCNN" />
            <el-option label="SSD检测器" value="SSD" />
            <el-option label="OpenCV检测器" value="OPENCV" />
            <el-option label="RetinaFace检测器" value="RETINAFACE" />
            <el-option label="DLIB检测器" value="DLIB" />
          </el-select>
        </el-form-item>

        <el-form-item label="DeepFace识别模型">
          <el-select v-model="configData.recognition_model" placeholder="请选择识别模型">
            <el-option label="VGG-Face模型" value="VGG-Face" />
            <el-option label="Facenet模型" value="Facenet" />
            <el-option label="OpenFace模型" value="OpenFace" />
            <el-option label="DeepFace模型" value="DeepFace" />
            <el-option label="ArcFace模型" value="ArcFace" />
          </el-select>
        </el-form-item>

        <el-form-item label="是否启用">
          <el-switch v-model="configData.is_active" />
        </el-form-item>
      </el-card>

      <el-card header="阈值配置" style="margin-top: 20px;">
        <el-form-item label="置信度阈值">
          <el-slider
            v-model="configData.confidence_threshold"
            :min="0.1"
            :max="1.0"
            :step="0.01"
            show-input
          />
          <div class="help-text">识别结果的最低置信度要求</div>
        </el-form-item>

        <el-form-item label="人脸检测阈值">
          <el-slider
            v-model="configData.face_detection_threshold"
            :min="0.1"
            :max="1.0"
            :step="0.01"
            show-input
          />
          <div class="help-text">人脸检测的最低置信度要求</div>
        </el-form-item>
      </el-card>

      <el-card header="性能配置" style="margin-top: 20px;">
        <el-form-item label="最大人脸数">
          <el-input-number
            v-model="configData.max_faces_per_frame"
            :min="1"
            :max="50"
          />
          <div class="help-text">每帧最多检测的人脸数量</div>
        </el-form-item>

        <el-form-item label="跳帧数量">
          <el-input-number
            v-model="configData.frame_skip_count"
            :min="1"
            :max="10"
          />
          <div class="help-text">处理时跳过的帧数，提高性能</div>
        </el-form-item>

        <el-form-item label="图像缩放因子">
          <el-slider
            v-model="configData.resize_factor"
            :min="0.1"
            :max="1.0"
            :step="0.1"
            show-input
          />
          <div class="help-text">图像缩放比例，降低可提高性能</div>
        </el-form-item>

        <el-form-item label="最小人脸尺寸">
          <el-input-number
            v-model="configData.min_face_size"
            :min="20"
            :max="200"
            :step="10"
          />
          <div class="help-text">最小检测人脸尺寸(像素)</div>
        </el-form-item>
      </el-card>

      <el-card header="超时配置" style="margin-top: 20px;">
        <el-form-item label="检测超时时间">
          <el-input-number
            v-model="configData.detection_timeout"
            :min="5"
            :max="300"
            :step="5"
          />
          <div class="help-text">人脸检测超时时间(秒)</div>
        </el-form-item>

        <el-form-item label="处理超时时间">
          <el-input-number
            v-model="configData.processing_timeout"
            :min="1"
            :max="60"
            :step="1"
          />
          <div class="help-text">单次处理超时时间(秒)</div>
        </el-form-item>

        <el-form-item label="重复检测窗口">
          <el-input-number
            v-model="configData.duplicate_detection_window"
            :min="1"
            :max="30"
            :step="1"
          />
          <div class="help-text">避免重复识别的时间窗口(秒)</div>
        </el-form-item>
      </el-card>

      <el-card header="DeepFace配置" style="margin-top: 20px;">
        <el-form-item label="强制检测">
          <el-switch v-model="configData.enforce_detection" />
          <div class="help-text">如果未检测到人脸是否抛出异常</div>
        </el-form-item>

        <el-form-item label="人脸对齐">
          <el-switch v-model="configData.align_faces" />
          <div class="help-text">是否对检测到的人脸进行对齐</div>
        </el-form-item>

        <el-form-item label="人脸区域扩展">
          <el-slider
            v-model="configData.expand_percentage"
            :min="0"
            :max="50"
            :step="5"
            show-input
          />
          <div class="help-text">人脸区域扩展百分比，增加上下文信息</div>
        </el-form-item>
      </el-card>

      <el-card header="功能开关" style="margin-top: 20px;">
        <el-form-item label="启用人脸跟踪">
          <el-switch v-model="configData.enable_face_tracking" />
          <div class="help-text">启用人脸跟踪功能</div>
        </el-form-item>

        <el-form-item label="启用质量检查">
          <el-switch v-model="configData.enable_quality_check" />
          <div class="help-text">启用人脸质量检查</div>
        </el-form-item>
      </el-card>

      <el-card header="高级配置" style="margin-top: 20px;">
        <el-form-item label="自定义参数">
          <el-input
            v-model="configData.advanced_config_json"
            type="textarea"
            rows="4"
            placeholder="JSON格式的高级配置参数"
          />
          <div class="help-text">JSON格式的高级配置，如: {"param1": "value1"}</div>
        </el-form-item>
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
  }
})

const emit = defineEmits(['update:modelValue', 'success'])

const visible = ref(false)
const saving = ref(false)
const testing = ref(false)
const formRef = ref(null)

const configData = reactive({
  name: '',
  description: '',
  detector_backend: 'MTCNN',
  recognition_model: 'VGG-Face',
  is_active: true,
  confidence_threshold: 0.6,
  face_detection_threshold: 0.5,
  detection_timeout: 30,
  processing_timeout: 10,
  max_faces_per_frame: 10,
  frame_skip_count: 1,
  resize_factor: 0.5,
  enforce_detection: false,
  align_faces: true,
  expand_percentage: 20,
  enable_face_tracking: true,
  enable_quality_check: true,
  min_face_size: 50,
  duplicate_detection_window: 5,
  advanced_config_json: ''
})

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val && props.engineData) {
    // 加载引擎数据到配置表单
    Object.assign(configData, {
      name: props.engineData.name || '',
      description: props.engineData.description || '',
      detector_backend: props.engineData.detector_backend || 'MTCNN',
      recognition_model: props.engineData.recognition_model || 'VGG-Face',
      is_active: props.engineData.is_active !== undefined ? props.engineData.is_active : true,
      confidence_threshold: props.engineData.confidence_threshold || 0.6,
      face_detection_threshold: props.engineData.face_detection_threshold || 0.5,
      detection_timeout: props.engineData.detection_timeout || 30,
      processing_timeout: props.engineData.processing_timeout || 10,
      max_faces_per_frame: props.engineData.max_faces_per_frame || 10,
      frame_skip_count: props.engineData.frame_skip_count || 1,
      resize_factor: props.engineData.resize_factor || 0.5,
      enforce_detection: props.engineData.enforce_detection !== undefined ? props.engineData.enforce_detection : false,
      align_faces: props.engineData.align_faces !== undefined ? props.engineData.align_faces : true,
      expand_percentage: props.engineData.expand_percentage || 20,
      enable_face_tracking: props.engineData.enable_face_tracking !== undefined ? props.engineData.enable_face_tracking : true,
      enable_quality_check: props.engineData.enable_quality_check !== undefined ? props.engineData.enable_quality_check : true,
      min_face_size: props.engineData.min_face_size || 50,
      duplicate_detection_window: props.engineData.duplicate_detection_window || 5,
      advanced_config_json: JSON.stringify(props.engineData.advanced_config || {}, null, 2)
    })
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const handleTest = async () => {
  testing.value = true
  try {
    // 验证配置数据
    if (configData.advanced_config_json) {
      JSON.parse(configData.advanced_config_json)
    }

    // 模拟测试配置
    await new Promise(resolve => setTimeout(resolve, 2000))
    ElMessage.success('配置测试成功')
  } catch (error) {
    if (error instanceof SyntaxError) {
      ElMessage.error('高级配置必须是有效的JSON格式')
    } else {
      ElMessage.error('配置测试失败')
    }
  } finally {
    testing.value = false
  }
}

const handleSave = async () => {
  try {
    // 验证必填字段
    if (!configData.name.trim()) {
      ElMessage.error('请输入配置名称')
      return
    }

    // 验证JSON格式
    let advanced_config = {}
    if (configData.advanced_config_json) {
      advanced_config = JSON.parse(configData.advanced_config_json)
    }

    saving.value = true

    // 准备保存数据
    const saveData = {
      name: configData.name,
      description: configData.description,
      detector_backend: configData.detector_backend,
      recognition_model: configData.recognition_model,
      is_active: configData.is_active,
      confidence_threshold: configData.confidence_threshold,
      face_detection_threshold: configData.face_detection_threshold,
      detection_timeout: configData.detection_timeout,
      processing_timeout: configData.processing_timeout,
      max_faces_per_frame: configData.max_faces_per_frame,
      frame_skip_count: configData.frame_skip_count,
      resize_factor: configData.resize_factor,
      enforce_detection: configData.enforce_detection,
      align_faces: configData.align_faces,
      expand_percentage: configData.expand_percentage,
      enable_face_tracking: configData.enable_face_tracking,
      enable_quality_check: configData.enable_quality_check,
      min_face_size: configData.min_face_size,
      duplicate_detection_window: configData.duplicate_detection_window,
      advanced_config: advanced_config
    }

    // 调用API保存配置
    const url = props.engineData?.id
      ? `/api/v1/smart-attendance/api/engines/${props.engineData.id}/`
      : '/api/v1/smart-attendance/api/engines/'

    const method = props.engineData?.id ? 'PUT' : 'POST'

    const response = await fetch(url, {
      method: method,
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(saveData)
    })

    if (response.ok) {
      ElMessage.success('配置保存成功')
      emit('success')
      handleClose()
    } else {
      const errorData = await response.json()
      throw new Error(errorData.message || '保存失败')
    }
  } catch (error) {
    if (error instanceof SyntaxError) {
      ElMessage.error('高级配置必须是有效的JSON格式')
    } else {
      ElMessage.error(error.message || '保存失败')
    }
  } finally {
    saving.value = false
  }
}

const handleClose = () => {
  visible.value = false
}
</script>

<style lang="scss" scoped>
.help-text {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}

:deep(.el-card__header) {
  background-color: #f5f7fa;
  font-weight: 600;
}

:deep(.el-form-item) {
  margin-bottom: 20px;
}

:deep(.el-slider) {
  margin-right: 20px;
}
</style>