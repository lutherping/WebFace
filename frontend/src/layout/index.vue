<template>
  <div class="layout-container">
    <div class="layout-header">
      <h1>监狱人脸识别智能点名系统</h1>
    </div>
    <div class="layout-main">
      <div class="layout-sidebar">
        <el-menu
          :default-active="activeMenu"
          class="sidebar-menu"
          @select="handleMenuSelect"
        >
          <el-menu-item index="/dashboard">
            <el-icon><Monitor /></el-icon>
            <span>系统概览</span>
          </el-menu-item>
          <el-sub-menu index="/faces">
            <template #title>
              <el-icon><User /></el-icon>
              <span>人员管理</span>
            </template>
            <el-menu-item index="/faces/persons">人员列表</el-menu-item>
          </el-sub-menu>
          <el-sub-menu index="/cameras">
            <template #title>
              <el-icon><Camera /></el-icon>
              <span>设备管理</span>
            </template>
            <el-menu-item index="/cameras/list">设备列表</el-menu-item>
          </el-sub-menu>
          <el-sub-menu index="/attendance">
            <template #title>
              <el-icon><Calendar /></el-icon>
              <span>考勤管理</span>
            </template>
            <el-menu-item index="/attendance/records">考勤记录</el-menu-item>
          </el-sub-menu>
          <el-sub-menu index="/smart-attendance">
            <template #title>
              <el-icon><VideoCamera /></el-icon>
              <span>智能点名</span>
            </template>
            <el-menu-item index="/smart-attendance/main">智能点名系统</el-menu-item>
            <el-menu-item index="/smart-attendance/config">识别配置</el-menu-item>
          </el-sub-menu>
          <el-sub-menu index="/recognition">
            <template #title>
              <el-icon><Cpu /></el-icon>
              <span>识别引擎</span>
            </template>
            <el-menu-item index="/recognition/engines">引擎管理</el-menu-item>
          </el-sub-menu>
        </el-menu>
      </div>
      <div class="layout-content">
        <router-view />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Monitor, User, Camera, Calendar, Cpu, VideoCamera } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()

const activeMenu = computed(() => route.path)

const handleMenuSelect = (index) => {
  if (index !== route.path) {
    router.push(index)
  }
}
</script>

<style lang="scss" scoped>
.layout-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.layout-header {
  height: 60px;
  background: #001529;
  display: flex;
  align-items: center;
  padding: 0 20px;
  color: white;
  
  h1 {
    font-size: 18px;
    font-weight: 500;
  }
}

.layout-main {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.layout-sidebar {
  width: 250px;
  background: #fff;
  border-right: 1px solid #e8e8e8;
  overflow-y: auto;
  
  .sidebar-menu {
    border-right: none;
    height: 100%;
  }
}

.layout-content {
  flex: 1;
  padding: 20px;
  background: #f5f5f5;
  overflow-y: auto;
}
</style> 