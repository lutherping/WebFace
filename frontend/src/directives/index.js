// 权限指令
const permission = {
  mounted(el, binding) {
    const { value } = binding
    const roles = ['admin'] // 这里可以从store获取用户角色
    
    if (value && value instanceof Array && value.length > 0) {
      const hasPermission = roles.some(role => value.includes(role))
      if (!hasPermission) {
        el.parentNode && el.parentNode.removeChild(el)
      }
    }
  }
}

// 加载指令
const loading = {
  mounted(el, binding) {
    if (binding.value) {
      el.classList.add('loading')
    }
  },
  updated(el, binding) {
    if (binding.value) {
      el.classList.add('loading')
    } else {
      el.classList.remove('loading')
    }
  }
}

// 防抖指令
const debounce = {
  mounted(el, binding) {
    let timer
    el.addEventListener('click', () => {
      if (timer) {
        clearTimeout(timer)
      }
      timer = setTimeout(() => {
        binding.value()
      }, 1000)
    })
  }
}

export const setupDirectives = (app) => {
  app.directive('permission', permission)
  app.directive('loading', loading)
  app.directive('debounce', debounce)
} 