import { createApp } from 'vue'
import { createPinia } from 'pinia'
import axios from 'axios'
import Cookies from 'js-cookie'
import "bootstrap/dist/css/bootstrap.css"
import "bootstrap-icons/font/bootstrap-icons.min.css"
import "bootstrap"
import "notyf/notyf.min.css"

import './assets/main.css'

import App from './App.vue'
import router from './router'
import useProfileStore from '@/stores/profileStore'
import notyf from '@/notify'
import { getErrorDetail } from '@/api'

axios.interceptors.request.use(config => {
  const token = Cookies.get('csrftoken')
  if (token) {
    config.headers['X-CSRFToken'] = token
  }
  return config
})

axios.interceptors.response.use(
  response => response,
  async error => {
    const detail = await getErrorDetail(error, 'Произошла ошибка')
    if (error.response?.status === 403 && detail === 'Требуется подтверждение через 2FA') {
      const profileStore = useProfileStore()
      profileStore.markOtpInactive()
      notyf.error(
        profileStore.hasOtpSetup
          ? 'Введите код 2FA'
          : 'Настройте 2FA для выполнения операций'
      )
      if (router.currentRoute.value.path !== '/totp') {
        router.push('/totp')
      }
    } else if (!error.config?.skipErrorToast) {
      notyf.error(detail)
    }
    return Promise.reject(error)
  }
)

const app = createApp(App)

router.afterEach(() => {
  document.querySelectorAll('.modal-backdrop').forEach(el => el.remove())
  document.body.classList.remove('modal-open')
  document.body.style.removeProperty('overflow')
  document.body.style.removeProperty('padding-right')
})

app.use(createPinia())
app.use(router)

app.mount('#app')