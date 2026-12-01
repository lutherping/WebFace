import { defineStore } from 'pinia'
import { ref, reactive } from 'vue'

export const useAppStore = defineStore('app', () => {
  // 侧边栏状态
  const sidebar = reactive({
    opened: true,
    withoutAnimation: false
  })
  
  // 设备状态
  const device = ref('desktop')
  
  // 主题模式
  const theme = ref('light')
  
  // 系统设置
  const settings = reactive({
    title: '监狱人脸识别智能点名系统',
    logo: '/logo.png',
    fixedHeader: true,
    showLogo: true,
    showTagsView: true,
    showSidebar: true,
    uniqueOpened: false,
    pageSize: 20,
    autoRefresh: true,
    refreshInterval: 30000 // 30秒
  })
  
  // 加载状态
  const loading = ref(false)
  
  // 初始化应用
  const initApp = () => {
    // 从localStorage恢复设置
    const savedSettings = localStorage.getItem('app-settings')
    if (savedSettings) {
      Object.assign(settings, JSON.parse(savedSettings))
    }
    
    const savedSidebar = localStorage.getItem('sidebar-status')
    if (savedSidebar) {
      sidebar.opened = JSON.parse(savedSidebar)
    }
    
    const savedTheme = localStorage.getItem('theme')
    if (savedTheme) {
      theme.value = savedTheme
      document.documentElement.setAttribute('data-theme', savedTheme)
    }
  }
  
  // 切换侧边栏
  const toggleSidebar = () => {
    sidebar.opened = !sidebar.opened
    sidebar.withoutAnimation = false
    localStorage.setItem('sidebar-status', JSON.stringify(sidebar.opened))
  }
  
  // 关闭侧边栏
  const closeSidebar = (withoutAnimation = false) => {
    sidebar.opened = false
    sidebar.withoutAnimation = withoutAnimation
    localStorage.setItem('sidebar-status', JSON.stringify(false))
  }
  
  // 设置设备类型
  const setDevice = (type) => {
    device.value = type
  }
  
  // 切换主题
  const toggleTheme = () => {
    theme.value = theme.value === 'light' ? 'dark' : 'light'
    document.documentElement.setAttribute('data-theme', theme.value)
    localStorage.setItem('theme', theme.value)
  }
  
  // 更新设置
  const updateSettings = (newSettings) => {
    Object.assign(settings, newSettings)
    localStorage.setItem('app-settings', JSON.stringify(settings))
  }
  
  // 设置加载状态
  const setLoading = (status) => {
    loading.value = status
  }
  
  return {
    sidebar,
    device,
    theme,
    settings,
    loading,
    initApp,
    toggleSidebar,
    closeSidebar,
    setDevice,
    toggleTheme,
    updateSettings,
    setLoading
  }
}) 