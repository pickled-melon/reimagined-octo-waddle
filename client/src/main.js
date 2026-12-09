import { createApp } from 'vue'
import { createPinia } from 'pinia'
import axios from 'axios'
import "bootstrap/dist/css/bootstrap.css"
import "bootstrap-icons/font/bootstrap-icons.min.css"
import "bootstrap/dist/js/bootstrap"
import "notyf/notyf.min.css"

import './assets/main.css'

import App from './App.vue'
import router from './router'
import useProfileStore from '@/stores/profileStore'
import notyf from '@/notify'

axios.interceptors.response.use(
  response => response,
  async error => {
    if (error.response?.status === 403) {
      let data = error.response.data
      if (data instanceof Blob) {
        try {
          data = JSON.parse(await data.text())
        } catch {
          data = {}
        }
      }
      if (data?.detail === 'Требуется подтверждение через 2FA') {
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
      }
    }
    return Promise.reject(error)
  }
)

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')