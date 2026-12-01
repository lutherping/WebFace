<template>
  <div class="person-list-container">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h2>人员管理</h2>
        <p>管理监狱人员信息及人脸数据</p>
      </div>
      <div class="header-right">
        <el-button type="primary" icon="Plus" @click="handleAdd">
          新增人员
        </el-button>
        <el-button icon="Upload" @click="handleBatchImport">
          批量导入
        </el-button>
      </div>
    </div>

    <!-- 搜索区域 -->
    <el-card class="search-card">
      <el-form :model="searchForm" inline>
        <el-form-item label="姓名">
          <el-input
            v-model="searchForm.name"
            placeholder="请输入姓名"
            clearable
            style="width: 160px"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="囚号">
          <el-input
            v-model="searchForm.prisoner_number"
            placeholder="请输入囚号"
            clearable
            style="width: 160px"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="身份证号">
          <el-input
            v-model="searchForm.id_card"
            placeholder="请输入身份证号"
            clearable
            style="width: 180px"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="监室号">
          <el-input
            v-model="searchForm.cell_number"
            placeholder="请输入监室号"
            clearable
            style="width: 120px"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择状态" clearable style="width: 120px">
            <el-option label="在监" value="ACTIVE" />
            <el-option label="释放" value="RELEASED" />
            <el-option label="转移" value="TRANSFERRED" />
            <el-option label="暂停" value="SUSPENDED" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleSearch">
            搜索
          </el-button>
          <el-button icon="Refresh" @click="handleReset">
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 数据表格 -->
    <el-card class="table-card">
      <el-table
        v-loading="loading"
        :data="personList"
        stripe
        style="width: 100%"
        :header-cell-style="{ background: '#f5f7fa', color: '#606266' }"
      >
        <el-table-column type="index" label="序号" width="60" align="center" />

        <el-table-column label="头像" width="80" align="center">
          <template #default="{ row }">
            <el-avatar
              :size="50"
              :src="row.avatar_url || '/static/images/default-avatar.svg'"
              :alt="row.name"
              fit="cover"
            >
              <el-icon v-if="!row.avatar_url"><User /></el-icon>
            </el-avatar>
          </template>
        </el-table-column>

        <el-table-column prop="name" label="姓名" min-width="100" show-overflow-tooltip />

        <el-table-column label="性别" width="60" align="center">
          <template #default="{ row }">
            <el-tag :type="row.gender === 'M' ? 'primary' : 'danger'" size="small">
              {{ row.gender === 'M' ? '男' : '女' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="prisoner_number" label="囚号" min-width="100" show-overflow-tooltip />

        <el-table-column prop="cell_number" label="监室号" width="80" align="center" />

        <el-table-column prop="id_card" label="身份证号" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <span>{{ row.id_card ? row.id_card.replace(/(\d{6})\d{8}(\d{4})/, '$1********$2') : '-' }}</span>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="70" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusColor(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="人脸数量" width="90" align="center">
          <template #default="{ row }">
            <div class="face-count-cell">
              <div class="face-count-display">
                <el-icon class="face-icon"><Camera /></el-icon>
                <span class="face-count-number" :class="{ 'has-faces': (row.face_count || 0) > 0 }">
                  {{ row.face_count !== undefined ? row.face_count : 0 }}
                </span>
              </div>
              <el-button
                size="small"
                :type="(row.face_count || 0) > 0 ? 'primary' : 'default'"
                @click="handleViewFaces(row)"
                class="face-view-btn"
              >
                {{ (row.face_count || 0) > 0 ? '管理' : '采集' }}
              </el-button>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="入监日期" min-width="100" align="center">
          <template #default="{ row }">
            {{ row.entry_date || '-' }}
          </template>
        </el-table-column>

        <el-table-column label="操作" min-width="120" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-button
                size="small"
                icon="Edit"
                circle
                @click="handleEdit(row)"
                title="编辑"
              />
              <el-button
                size="small"
                icon="Camera"
                circle
                @click="handleManageFaces(row)"
                title="人脸管理"
              />
              <el-button
                size="small"
                type="danger"
                icon="Delete"
                circle
                @click="handleDelete(row)"
                title="删除"
              />
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 新增/编辑人员对话框 -->
    <PersonFormDialog
      v-model="dialogVisible"
      :person-data="currentPerson"
      :is-edit="isEdit"
      @success="handleFormSuccess"
    />

    <!-- 人脸管理对话框 -->
    <FaceManageDialog
      v-model="faceDialogVisible"
      :person-data="currentPerson"
      @success="handleFaceSuccess"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { User, Camera } from '@element-plus/icons-vue'
import PersonFormDialog from './components/PersonFormDialog.vue'
import FaceManageDialog from './components/FaceManageDialog.vue'

// 响应式数据
const loading = ref(false)
const dialogVisible = ref(false)
const faceDialogVisible = ref(false)
const isEdit = ref(false)
const currentPerson = ref(null)

// 搜索表单
const searchForm = reactive({
  name: '',
  prisoner_number: '',
  id_card: '',
  cell_number: '',
  status: ''
})

// 分页数据
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0
})

// 人员列表
const personList = ref([])

// 状态映射
const statusMap = {
  ACTIVE: { text: '在监', color: 'success' },
  RELEASED: { text: '释放', color: 'info' },
  TRANSFERRED: { text: '转移', color: 'warning' },
  SUSPENDED: { text: '暂停', color: 'danger' }
}

// 方法
const getStatusText = (status) => statusMap[status]?.text || '未知'
const getStatusColor = (status) => statusMap[status]?.color || 'info'

const formatDate = (dateString) => {
  if (!dateString) return '-'
  return new Date(dateString).toLocaleString('zh-CN')
}

// 加载人员列表
const loadPersonList = async () => {
  loading.value = true
  try {
    // 构建查询参数
    const params = new URLSearchParams()
    params.append('page', pagination.page)
    params.append('page_size', pagination.pageSize)

    // 添加搜索条件
    if (searchForm.name) params.append('name', searchForm.name)
    if (searchForm.prisoner_number) params.append('prisoner_number', searchForm.prisoner_number)
    if (searchForm.id_card) params.append('id_card', searchForm.id_card)
    if (searchForm.cell_number) params.append('cell_number', searchForm.cell_number)
    if (searchForm.status) params.append('status', searchForm.status)

    // 调用API获取人员列表
    const response = await fetch(`/api/v1/faces/persons/?${params.toString()}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json'
      }
    })

    if (response.ok) {
      const data = await response.json()
      personList.value = data.results || data || []
      pagination.total = data.count || personList.value.length
    } else {
      throw new Error('Failed to fetch persons')
    }
  } catch (error) {
    ElMessage.error('加载人员列表失败')
    console.error('Load person list error:', error)
    personList.value = []
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  loadPersonList()
}

// 重置搜索
const handleReset = () => {
  Object.keys(searchForm).forEach(key => {
    searchForm[key] = ''
  })
  pagination.page = 1
  loadPersonList()
}

// 新增人员
const handleAdd = () => {
  currentPerson.value = null
  isEdit.value = false
  dialogVisible.value = true
}

// 编辑人员
const handleEdit = (person) => {
  currentPerson.value = { ...person }
  isEdit.value = true
  dialogVisible.value = true
}

// 管理人脸
const handleManageFaces = (person) => {
  currentPerson.value = person
  faceDialogVisible.value = true
}

// 查看人脸
const handleViewFaces = (person) => {
  handleManageFaces(person)
}

// 删除人员
const handleDelete = async (person) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除人员 "${person.name}" 吗？删除后将无法恢复。`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const response = await fetch(`/api/v1/faces/persons/${person.id}/`, {
      method: 'DELETE'
    })

    if (response.ok) {
      ElMessage.success('删除成功')
      loadPersonList()
    } else {
      throw new Error('Delete failed')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
      console.error('Delete person error:', error)
    }
  }
}

// 批量导入
const handleBatchImport = () => {
  ElMessage.info('批量导入功能')
}

// 分页大小变化
const handleSizeChange = (size) => {
  pagination.pageSize = size
  pagination.page = 1
  loadPersonList()
}

// 当前页变化
const handleCurrentChange = (page) => {
  pagination.page = page
  loadPersonList()
}

// 表单提交成功
const handleFormSuccess = () => {
  dialogVisible.value = false
  loadPersonList()
}

// 人脸管理成功
const handleFaceSuccess = () => {
  faceDialogVisible.value = false
  loadPersonList()
}

// 生命周期
onMounted(() => {
  loadPersonList()
})
</script>

<style lang="scss" scoped>
.person-list-container {
  padding: 20px;

  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 20px;

    .header-left {
      h2 {
        margin: 0;
        font-size: 24px;
        color: #1f2937;
        font-weight: 600;
      }

      p {
        margin: 8px 0 0;
        color: #6b7280;
        font-size: 14px;
      }
    }

    .header-right {
      display: flex;
      gap: 12px;
    }
  }

  .search-card {
    margin-bottom: 20px;

    :deep(.el-card__body) {
      padding: 16px 20px;
    }

    .el-form {
      .el-form-item {
        margin-bottom: 0;
        margin-right: 16px;

        &:last-child {
          margin-right: 0;
        }
      }
    }
  }

  .table-card {
    :deep(.el-card__body) {
      padding: 0;
    }

    .el-table {
      border-radius: 8px;
      overflow: hidden;

      .el-table__header {
        th {
          background-color: #f8fafc;
          border-bottom: 1px solid #e2e8f0;
          font-weight: 600;
          color: #374151;
        }
      }

      .el-table__body {
        tr {
          &:hover {
            background-color: #f8fafc;
          }
        }

        td {
          border-bottom: 1px solid #f1f5f9;
          padding: 12px 0;
        }
      }
    }

    .pagination-container {
      display: flex;
      justify-content: flex-end;
      margin-top: 20px;
      padding: 0 20px 20px;
    }
  }
}

// 头像样式优化
:deep(.el-avatar) {
  border: 2px solid #e5e7eb;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

// 人脸数量列样式
.face-count-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;

  .face-count-display {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 2px 6px;
    border-radius: 10px;
    background-color: #f5f7fa;
    border: 1px solid #e4e7ed;

    .face-icon {
      font-size: 12px;
      color: #909399;
    }

    .face-count-number {
      font-size: 12px;
      font-weight: 600;
      color: #909399;
      min-width: 14px;
      text-align: center;

      &.has-faces {
        color: #67c23a;
      }
    }
  }

  .face-view-btn {
    font-size: 11px;
    padding: 2px 8px;
    height: 22px;
    line-height: 1;
    border-radius: 11px;
  }
}

// 操作按钮样式优化
.action-buttons {
  display: flex;
  gap: 6px;
  justify-content: center;

  .el-button {
    &.is-circle {
      width: 28px;
      height: 28px;
      padding: 0;

      .el-icon {
        font-size: 14px;
      }
    }
  }
}
</style>