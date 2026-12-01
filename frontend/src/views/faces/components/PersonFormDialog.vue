<template>
  <el-dialog
    :model-value="modelValue"
    :title="isEdit ? '编辑人员' : '新增人员'"
    width="600px"
    :before-close="handleClose"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <el-form
      ref="formRef"
      :model="formData"
      :rules="formRules"
      label-width="100px"
    >
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="姓名" prop="name" required>
            <el-input
              v-model="formData.name"
              placeholder="请输入姓名"
              maxlength="50"
              show-word-limit
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="性别" prop="gender">
            <el-radio-group v-model="formData.gender">
              <el-radio value="M">男</el-radio>
              <el-radio value="F">女</el-radio>
            </el-radio-group>
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="身份证号" prop="id_card" required>
            <el-input
              v-model="formData.id_card"
              placeholder="请输入身份证号"
              maxlength="18"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="囚号" prop="prisoner_number" required>
            <el-input
              v-model="formData.prisoner_number"
              placeholder="请输入囚号"
              maxlength="20"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="出生日期" prop="birth_date">
            <el-date-picker
              v-model="formData.birth_date"
              type="date"
              placeholder="请选择出生日期"
              style="width: 100%"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              :disabled-date="(time) => time.getTime() > Date.now()"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="入监日期" prop="entry_date">
            <el-date-picker
              v-model="formData.entry_date"
              type="date"
              placeholder="请选择入监日期"
              style="width: 100%"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              :disabled-date="(time) => time.getTime() > Date.now()"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="监室号" prop="cell_number">
            <el-input
              v-model="formData.cell_number"
              placeholder="请输入监室号"
              maxlength="20"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="出监日期" prop="release_date">
            <el-date-picker
              v-model="formData.release_date"
              type="date"
              placeholder="请选择出监日期（可选）"
              style="width: 100%"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              clearable
            />
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="状态" prop="status">
        <el-select v-model="formData.status" placeholder="请选择状态">
          <el-option label="在监" value="ACTIVE" />
          <el-option label="释放" value="RELEASED" />
          <el-option label="转移" value="TRANSFERRED" />
          <el-option label="暂停" value="SUSPENDED" />
        </el-select>
      </el-form-item>

      <el-form-item label="备注" prop="remarks">
        <el-input
          v-model="formData.remarks"
          type="textarea"
          placeholder="请输入备注信息"
          :rows="2"
          maxlength="500"
          show-word-limit
        />
      </el-form-item>


    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" :loading="loading" @click="handleSubmit">
          {{ isEdit ? '更新' : '创建' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

// 组件属性
const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  personData: {
    type: Object,
    default: null
  },
  isEdit: {
    type: Boolean,
    default: false
  }
})

// 组件事件
const emit = defineEmits(['update:modelValue', 'success'])

// 响应式数据
const formRef = ref()
const loading = ref(false)

// 表单数据
const formData = reactive({
  name: '',
  prisoner_number: '',
  gender: 'M',
  birth_date: '',
  id_card: '',
  cell_number: '',
  entry_date: '',
  release_date: '',
  status: 'ACTIVE',
  remarks: ''
})

// 表单验证规则
const formRules = {
  name: [
    { required: true, message: '请输入姓名', trigger: 'blur' },
    { min: 2, max: 50, message: '姓名长度在 2 到 50 个字符', trigger: 'blur' }
  ],
  prisoner_number: [
    { required: true, message: '请输入囚号', trigger: 'blur' },
    { min: 2, max: 20, message: '囚号长度在 2 到 20 个字符', trigger: 'blur' }
  ],
  id_card: [
    { required: true, message: '请输入身份证号', trigger: 'blur' },
    {
      pattern: /(^\d{15}$)|(^\d{18}$)|(^\d{17}(\d|X|x)$)/,
      message: '身份证号格式不正确',
      trigger: 'blur'
    }
  ],
  birth_date: [
    { required: true, message: '请选择出生日期', trigger: 'change' }
  ],
  entry_date: [
    { required: true, message: '请选择入监日期', trigger: 'change' }
  ]
}

// 计算属性

// 方法



// 重置表单
const resetForm = () => {
  Object.keys(formData).forEach(key => {
    if (key === 'gender') {
      formData[key] = 'M'
    } else if (key === 'status') {
      formData[key] = 'ACTIVE'
    } else {
      formData[key] = ''
    }
  })
  formRef.value?.clearValidate()
}

// 填充表单数据
const fillFormData = (data) => {
  if (data) {
    Object.keys(formData).forEach(key => {
      if (data[key] !== undefined) {
        formData[key] = data[key]
      }
    })
  }
}

// 提交表单
const handleSubmit = async () => {
  try {
    await formRef.value.validate()

    loading.value = true

    const url = props.isEdit
      ? `/api/v1/faces/persons/${props.personData.id}/`
      : '/api/v1/faces/persons/'

    const method = props.isEdit ? 'PUT' : 'POST'

    const response = await fetch(url, {
      method,
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(formData)
    })

    if (response.ok) {
      ElMessage.success(props.isEdit ? '更新成功' : '创建成功')
      emit('success')
    } else {
      const errorData = await response.json()
      console.error('API Error:', errorData)

      // 处理字段验证错误
      if (errorData && typeof errorData === 'object') {
        const errorMessages = []
        for (const [field, messages] of Object.entries(errorData)) {
          if (Array.isArray(messages)) {
            errorMessages.push(`${field}: ${messages.join(', ')}`)
          } else if (typeof messages === 'string') {
            errorMessages.push(`${field}: ${messages}`)
          }
        }
        if (errorMessages.length > 0) {
          throw new Error(errorMessages.join('\n'))
        }
      }

      throw new Error(errorData.message || errorData.detail || '操作失败')
    }
  } catch (error) {
    if (error.message !== 'cancel') {
      ElMessage.error(error.message || '操作失败')
      console.error('Submit error:', error)
    }
  } finally {
    loading.value = false
  }
}

// 关闭对话框
const handleClose = () => {
  emit('update:modelValue', false)
  resetForm()
}

// 监听对话框显示状态
watch(() => props.modelValue, (visible) => {
  if (visible) {
    if (props.isEdit && props.personData) {
      fillFormData(props.personData)
    } else {
      resetForm()
    }
  }
})
</script>

<style lang="scss" scoped>


.dialog-footer {
  text-align: right;
}
</style> 