import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        secure: false,
      },
      '/media': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        secure: false,
      },
      '/static': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        secure: false,
      }
    },
    cors: true
  },
  css: {
    preprocessorOptions: {
      scss: {
        additionalData: `@use "@/styles/variables.scss" as *;`,
      },
    },
  },
  build: {
    outDir: '../static/dist',
    assetsDir: 'assets',
    manifest: true,
    chunkSizeWarningLimit: 1000, // 提高警告阈值到1MB
    rollupOptions: {
      input: 'src/main.js',
      output: {
        // 手动代码分割，优化监狱系统的加载性能
        manualChunks: {
          // 第三方库分离
          'vendor': ['vue', 'vue-router', 'pinia'],
          'element-plus': ['element-plus', '@element-plus/icons-vue'],
          'utils': ['axios', 'animate.css', 'nprogress'],

          // 监狱系统功能模块分离
          'monitor': [
            'src/views/monitor/MonitorScreen.vue'
          ],
          'smart-attendance': [
            'src/views/smart-attendance/SmartAttendanceNew.vue',
            'src/views/smart-attendance/SmartAttendanceConfig.vue'
          ],
          'cameras': [
            'src/views/cameras/CameraList.vue'
          ],
          'faces': [
            'src/views/faces/PersonList.vue'
          ],
          'attendance': [
            'src/views/attendance/AttendanceRecords.vue'
          ]
        }
      }
    }
  },
}) 