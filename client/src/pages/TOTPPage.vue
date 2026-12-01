<script setup>
import axios from 'axios';
import { ref, onBeforeMount } from 'vue';
import { useRouter } from 'vue-router';
import QrcodeVue from 'qrcode.vue';
import useProfileStore from '@/stores/profileStore';

const router = useRouter();
const profileStore = useProfileStore();

const totp_url = ref("");
const key = ref("");

onBeforeMount(() => {
  if (profileStore.otpActive) {
    router.back();
  }
});

async function onGenerateClick() {
  const r = await axios.post("/api/profile/refresh-totp/");
  totp_url.value = r.data.url;
  await profileStore.fetchMe();
}

async function checkKey() {
  const success = await profileStore.verifyOtp(key.value);
  if (success) {
    setTimeout(() => {
      router.back();
    }, 1500);
  }
}
</script>

<template>
  <div class="container py-4" style="max-width: 500px;">
    <h2 class="mb-4">
      <i class="bi bi-shield-lock me-2"></i>Двухфакторная аутентификация
    </h2>

    <div v-if="profileStore.hasOtpSetup && profileStore.otpActive" class="alert alert-success">
      <i class="bi bi-shield-check me-2"></i>
      Сессия 2FA активна. Осталось:
      <strong>
        {{ Math.floor(profileStore.otpExpiresIn / 60) }}:{{ String(profileStore.otpExpiresIn % 60).padStart(2, '0') }}
      </strong>
    </div>

    <div v-else-if="profileStore.hasOtpSetup" class="alert alert-warning">
      <i class="bi bi-exclamation-triangle me-2"></i>
      2FA настроена, но сессия истекла. Введите код из приложения-аутентификатора.
    </div>

    <div v-else class="alert alert-info">
      <i class="bi bi-info-circle me-2"></i>
      2FA не настроена. Нажмите «Сгенерировать код» и отсканируйте QR-код в приложении (Google Authenticator, Microsoft Authenticator и т.п.).
    </div>

    <div style="display: grid; gap: 12px;">
      <button @click="onGenerateClick" class="btn btn-primary">
        <i class="bi bi-qr-code me-1"></i>Сгенерировать код
      </button>

      <div v-if="totp_url" class="text-center">
        <QrcodeVue :value="totp_url" :size="250" />
      </div>

      <div class="row g-2">
        <div class="col">
          <input
            class="form-control"
            type="text"
            v-model="key"
            placeholder="6-значный код"
            maxlength="6"
            inputmode="numeric"
          >
        </div>
        <div class="col-auto">
          <button @click="checkKey" class="btn btn-success">
            <i class="bi bi-check-lg me-1"></i>Подтвердить
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
