import { createRouter, createWebHistory } from 'vue-router'
import NProgress from 'nprogress'

// 导入布局组件
const Layout = () => import('@/layout/index.vue')

// 导入页面组件
const Overview = () => import('@/views/dashboard/Overview.vue')

const routes = [
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: Overview,
        meta: { 
          title: '系统概览',
          icon: 'Monitor',
          breadcrumb: ['首页', '系统概览']
        }
      }
    ]
  },
  {
    path: '/faces',
    component: Layout,
    redirect: '/faces/persons',
    meta: { 
      title: '人员管理',
      icon: 'User'
    },
    children: [
      {
        path: 'persons',
        name: 'PersonList',
        component: () => import('@/views/faces/PersonList.vue'),
        meta: { 
          title: '人员列表',
          breadcrumb: ['首页', '人员管理', '人员列表']
        }
      }
    ]
  },
  {
    path: '/cameras',
    component: Layout,
    redirect: '/cameras/list',
    meta: { 
      title: '设备管理',
      icon: 'Camera'
    },
    children: [
      {
        path: 'list',
        name: 'CameraList',
        component: () => import('@/views/cameras/CameraList.vue'),
        meta: {
          title: '设备列表',
          breadcrumb: ['首页', '设备管理', '设备列表']
        }
      },

    ]
  },
  {
    path: '/attendance',
    component: Layout,
    redirect: '/attendance/records',
    meta: {
      title: '考勤管理',
      icon: 'Calendar'
    },
    children: [
      {
        path: 'records',
        name: 'AttendanceRecords',
        component: () => import('@/views/attendance/AttendanceRecords.vue'),
        meta: {
          title: '考勤记录',
          breadcrumb: ['首页', '考勤管理', '考勤记录']
        }
      }
    ]
  },
  {
    path: '/recognition',
    component: Layout,
    redirect: '/recognition/engines',
    meta: {
      title: '识别引擎',
      icon: 'Cpu'
    },
    children: [
      {
        path: 'engines',
        name: 'RecognitionEngines',
        component: () => import('@/views/recognition/RecognitionEngines.vue'),
        meta: {
          title: '引擎管理',
          breadcrumb: ['首页', '识别引擎', '引擎管理']
        }
      }
    ]
  },
  {
    path: '/smart-attendance',
    component: Layout,
    redirect: '/smart-attendance/main',
    meta: {
      title: '智能点名',
      icon: 'VideoCamera'
    },
    children: [
      {
        path: 'main',
        name: 'SmartAttendance',
        component: () => import('@/views/smart-attendance/SmartAttendanceNew.vue'),
        meta: {
          title: '智能点名系统',
          breadcrumb: ['首页', '智能点名', '智能点名系统']
        }
      },
      {
        path: 'config',
        name: 'SmartAttendanceConfig',
        component: () => import('@/views/smart-attendance/SmartAttendanceConfig.vue'),
        meta: {
          title: '识别配置',
          breadcrumb: ['首页', '智能点名', '识别配置']
        }
      }
    ]
  },
  {
    path: '/monitor',
    name: 'MonitorScreen',
    component: () => import('@/views/monitor/MonitorScreen.vue'),
    meta: {
      title: '监控大屏',
      hideLayout: true  // 不使用默认布局
    }
  },
  // AI助手测试页面已删除，功能已集成到智能点名系统中
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  }
})

// 路由守卫
router.beforeEach((to, from, next) => {
  NProgress.start()
  
  // 设置页面标题
  if (to.meta && to.meta.title) {
    document.title = `${to.meta.title} - 监狱人脸识别智能点名系统`
  } else {
    document.title = '监狱人脸识别智能点名系统'
  }
  
  next()
})

router.afterEach(() => {
  NProgress.done()
})

export default router 