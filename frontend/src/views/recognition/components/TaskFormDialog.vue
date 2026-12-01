<template>
  <el-dialog 
    v-model="visible" 
    :title="isEdit ? '编辑任务' : '新建任务'" 
    width="800px"
    @close="handleClose"
  >
    <el-form 
      ref="formRef" 
      :model="formData" 
      :rules="rules" 
      label-width="120px"
    >
      <el-form-item label="任务名称" prop="name">
        <el-input v-model="formData.name" placeholder="请输入任务名称" />
      </el-form-item>

      <el-form-item label="任务类型" prop="task_type">
        <el-select v-model="formData.task_type" placeholder="请选择任务类型">
          <el-option label="人脸识别" value="face_recognition" />
          <el-option label="人脸比对" value="face_comparison" />
          <el-option label="特征提取" value="feature_extraction" />
          <el-option label="批量处理" value="batch_processing" />
        </el-select>
      </el-form-item>

      <el-form-item label="识别引擎" prop="engine_id">
        <el-select v-model="formData.engine_id" placeholder="请选择识别引擎">
          <el-option 
            v-for="engine in availableEngines" 
            :key="engine.id"
            :label="engine.name" 
            :value="engine.id" 
          />
        </el-select>
      </el-form-item>

      <el-form-item label="优先级" prop="priority">
        <el-radio-group v-model="formData.priority">
          <el-radio label="low">低</el-radio>
          <el-radio label="medium">中</el-radio>
          <el-radio label="high">高</el-radio>
        </el-radio-group>
      </el-form-item>

      <el-form-item label="任务参数" prop="params">
        <el-input 
          v-model="formData.params" 
          type="textarea" 
          rows="5" 
          placeholder="请输入JSON格式的任务参数" 
        />
      </el-form-item>

      <el-form-item label="数据源" prop="data_source">
        <el-input 
          v-model="formData.data_source" 
          type="textarea" 
          rows="3" 
          placeholder="请输入数据源信息 (例如: 摄像头ID列表, 图片文件夹路径)" 
        />
      </el-form-item>

      <el-form-item label="定时执行">
        <el-switch v-model="formData.is_scheduled" />
      </el-form-item>

      <el-form-item v-if="formData.is_scheduled" label="执行时间">
        <el-date-picker
          v-model="formData.scheduled_time"
          type="datetime"
          placeholder="选择执行时间"
          value-format="YYYY-MM-DD HH:mm:ss"
        />
      </el-form-item>

      <el-form-item label="任务描述">
        <el-input 
          v-model="formData.description" 
          type="textarea" 
          rows="3" 
          placeholder="请输入任务描述" 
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
import { ref, reactive, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  taskData: {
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
const availableEngines = ref([])

const formData = reactive({
  name: '',
  task_type: '',
  engine_id: '',
  priority: 'medium',
  params: '',
  data_source: '',
  is_scheduled: false,
  scheduled_time: '',
  description: ''
})

const rules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  task_type: [{ required: true, message: '请选择任务类型', trigger: 'change' }],
  engine_id: [{ required: true, message: '请选择识别引擎', trigger: 'change' }],
  params: [{ required: true, message: '请输入任务参数', trigger: 'blur' }]
}

watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) {
    loadAvailableEngines()
    if (props.isEdit && props.taskData) {
      Object.assign(formData, {
        ...props.taskData,
        params: JSON.stringify(props.taskData.params, null, 2)
      })
    }
  }
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const loadAvailableEngines = async () => {
  // 模拟加载可用引擎
  availableEngines.value = [
    { id: '1', name: 'Face Recognition Engine' },
    { id: '2', name: 'OpenCV Engine' },
    { id: '3', name: 'DeepFace Engine' }
  ]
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
    
    try {
      JSON.parse(formData.params)
    } catch {
      ElMessage.error('任务参数必须是有效的JSON格式')
      return
    }
    
    loading.value = true
    
    // 这里添加实际的API调用
    // const response = await saveTaskAPI(formData)
    
    ElMessage.success(props.isEdit ? '任务更新成功' : '任务创建成功')
    emit('success')
    handleClose()
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('操作失败')
  } finally {
    loading.value = false
  }
}
</script> 