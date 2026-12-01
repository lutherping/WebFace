<template>
  <div class="overview-container">
    <div class="page-header">
      <h2>系统概览</h2>
      <p>监狱人脸识别智能点名系统运行状态</p>
    </div>
    
    <div class="stats-grid">
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card class="stats-card">
            <div class="stats-item">
              <div class="stats-icon">
                <el-icon color="#409EFF" size="40"><User /></el-icon>
              </div>
              <div class="stats-content">
                <div class="stats-value">
                  <span v-if="!loading">{{ stats.totalPersons }}</span>
                  <el-skeleton-item v-else variant="text" style="width: 60px; height: 28px;" />
                </div>
                <div class="stats-label">总人员数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :span="6">
          <el-card class="stats-card">
            <div class="stats-item">
              <div class="stats-icon">
                <el-icon color="#67C23A" size="40"><Camera /></el-icon>
              </div>
              <div class="stats-content">
                <div class="stats-value">
                  <span v-if="!loading">{{ stats.totalCameras }}</span>
                  <el-skeleton-item v-else variant="text" style="width: 60px; height: 28px;" />
                </div>
                <div class="stats-label">监控设备</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :span="6">
          <el-card class="stats-card">
            <div class="stats-item">
              <div class="stats-icon">
                <el-icon color="#E6A23C" size="40"><Calendar /></el-icon>
              </div>
              <div class="stats-content">
                <div class="stats-value">
                  <span v-if="!loading">{{ stats.todayAttendance }}</span>
                  <el-skeleton-item v-else variant="text" style="width: 60px; height: 28px;" />
                </div>
                <div class="stats-label">今日考勤</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :span="6">
          <el-card class="stats-card">
            <div class="stats-item">
              <div class="stats-icon">
                <el-icon color="#F56C6C" size="40"><Cpu /></el-icon>
              </div>
              <div class="stats-content">
                <div class="stats-value">
                  <span v-if="!loading">{{ stats.onlineEngines }}</span>
                  <el-skeleton-item v-else variant="text" style="width: 60px; height: 28px;" />
                </div>
                <div class="stats-label">识别引擎</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>
    
    <div class="content-grid">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>系统状态</span>
                <el-tag :type="systemStatus.type">{{ systemStatus.text }}</el-tag>
              </div>
            </template>
            <div class="status-list">
              <div class="status-item" v-for="item in statusItems" :key="item.name">
                <span class="status-name">{{ item.name }}</span>
                <el-tag :type="item.status === 'online' ? 'success' : 'danger'" size="small">
                  {{ item.status === 'online' ? '正常' : '异常' }}
                </el-tag>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :span="12">
          <el-card>
            <template #header>
              <span>最新识别记录</span>
            </template>
            <div class="recent-records">
              <div class="record-item" v-for="record in recentRecords" :key="record.id">
                <div class="record-info">
                  <div class="record-name">{{ record.person_name }}</div>
                  <div class="record-time">{{ record.time }}</div>
                </div>
                <el-tag :type="record.status === 'success' ? 'success' : 'warning'" size="small">
                  {{ record.status === 'success' ? '识别成功' : '识别失败' }}
                </el-tag>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { User, Camera, Calendar, Cpu } from '@element-plus/icons-vue'

// 统计数据
const stats = reactive({
  totalPersons: 0,
  totalCameras: 0,
  todayAttendance: 0,
  onlineEngines: 0
})

// 系统状态
const systemStatus = reactive({
  type: 'success',
  text: '加载中...'
})

// 状态项目
const statusItems = ref([])

// 最新识别记录
const recentRecords = ref([])

// 加载状态
const loading = ref(true)

// 定时器
let refreshTimer = null

onMounted(() => {
  // 加载系统数据
  loadSystemData()

  // 设置定时刷新（每30秒）
  refreshTimer = setInterval(() => {
    loadSystemData()
  }, 30000)
})

onUnmounted(() => {
  // 清理定时器
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
})

const loadSystemData = async () => {
  try {
    console.log('加载系统数据...')

    const response = await fetch('/api/v1/smart-attendance/api/sessions/system_overview/')
    if (response.ok) {
      const data = await response.json()

      // 更新统计数据
      Object.assign(stats, data.stats)

      // 更新系统状态
      Object.assign(systemStatus, data.systemStatus)

      // 更新状态项目
      statusItems.value = data.statusItems || []

      // 更新最新记录
      recentRecords.value = data.recentRecords || []

      console.log('✅ 系统数据加载成功', {
        totalPersons: stats.totalPersons,
        totalCameras: stats.totalCameras,
        todayAttendance: stats.todayAttendance,
        onlineEngines: stats.onlineEngines
      })
    } else {
      console.error('❌ 加载系统数据失败:', response.status)
      systemStatus.type = 'danger'
      systemStatus.text = '数据加载失败'
    }
  } catch (error) {
    console.error('❌ 加载系统数据异常:', error)
    systemStatus.type = 'danger'
    systemStatus.text = '连接异常'
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.overview-container {
  .page-header {
    margin-bottom: 24px;
    
    h2 {
      margin: 0;
      font-size: 24px;
      color: #1f2937;
    }
    
    p {
      margin: 8px 0 0;
      color: #6b7280;
    }
  }
  
  .stats-grid {
    margin-bottom: 24px;
    
    .stats-card {
      :deep(.el-card__body) {
        padding: 20px;
      }
      
      .stats-item {
        display: flex;
        align-items: center;
        
        .stats-icon {
          margin-right: 16px;
        }
        
        .stats-content {
          .stats-value {
            font-size: 28px;
            font-weight: 600;
            color: #1f2937;
            line-height: 1;
          }
          
          .stats-label {
            margin-top: 4px;
            font-size: 14px;
            color: #6b7280;
          }
        }
      }
    }
  }
  
  .content-grid {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    
    .status-list {
      .status-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 0;
        border-bottom: 1px solid #f3f4f6;
        
        &:last-child {
          border-bottom: none;
        }
        
        .status-name {
          font-weight: 500;
        }
      }
    }
    
    .recent-records {
      .record-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 0;
        border-bottom: 1px solid #f3f4f6;
        
        &:last-child {
          border-bottom: none;
        }
        
        .record-info {
          .record-name {
            font-weight: 500;
            margin-bottom: 4px;
          }
          
          .record-time {
            font-size: 12px;
            color: #6b7280;
          }
        }
      }
    }
  }
}
</style> 