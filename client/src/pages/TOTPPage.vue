<script setup>
import axios from 'axios';
import { ref } from 'vue';
import QrcodeVue from 'qrcode.vue';

const totp_url = ref("");
const key = ref("");
const status = ref("");

async function onGenerateClick() {
  const r = await axios.post("/api/profile/refresh-totp/");
  totp_url.value = r.data.url;
}

async function checkKey() {
  const r = await axios.post("/api/profile/validate-totp/", {
    key: key.value
  });
  status.value = r.data.status;
}
</script>

<template>
  <div style="display: grid; gap: 8px;">
    <button @click="onGenerateClick" class="btn btn-primary">Сгенерировать код</button>
    <QrcodeVue v-if="totp_url" :size="300" :value="totp_url" />
    <div class="row" style="gap: 4px;">
      <input class="form-control col" type="text" v-model="key">
      <button @click="checkKey" class="btn btn-success col-auto">Проверить</button>
    </div>
    {{ status }}
  </div>
</template>
