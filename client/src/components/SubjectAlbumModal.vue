<script setup>
import { ref, watch } from 'vue';
import axios from 'axios';

const props = defineProps({
  subject: { type: Object, default: () => ({}) },
  pictures: { type: Array, default: () => [] },
  canManage: { type: Boolean, default: false },
});

const emit = defineEmits(['refresh', 'show-picture']);

const pictureInput = ref();
const pendingUrls = ref([]);

function onFilesChange() {
  pendingUrls.value = Array.from(pictureInput.value.files, file => URL.createObjectURL(file));
}

function resetInput() {
  pendingUrls.value = [];
  if (pictureInput.value) pictureInput.value.value = '';
}

async function onUpload() {
  for (const file of pictureInput.value.files) {
    const formData = new FormData();
    formData.set('image', file);
    formData.set('subject', props.subject.id);
    await axios.post('/api/subject-pictures/', formData);
  }
  resetInput();
  emit('refresh');
}

async function onRemovePicture(picture) {
  if (!confirm('Удалить фотографию из альбома?')) return;
  await axios.delete(`/api/subject-pictures/${picture.id}/`);
  emit('refresh');
}

watch(() => props.subject, resetInput);
</script>

<template>
  <div class="modal fade" id="albumModal" tabindex="-1">
    <div class="modal-dialog modal-dialog-centered modal-lg">
      <div class="modal-content border-0 shadow">
        <div class="modal-header bg-light">
          <h5 class="modal-title"><i class="bi bi-images me-2"></i>Альбом — {{ subject.title }}</h5>
          <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
        </div>
        <div class="modal-body">
          <div v-if="pictures.length === 0" class="alert alert-info border-0">В альбоме пока нет фотографий.</div>
          <div v-else class="d-flex gap-3 flex-wrap mb-4">
            <div v-for="pic in pictures" :key="pic.id" class="position-relative">
              <img :src="pic.image" class="rounded shadow-sm" style="max-height: 120px; cursor: pointer;" alt="" @click="emit('show-picture', pic.image)" data-bs-toggle="modal" data-bs-target="#viewPictureModal">
              <button v-if="canManage" type="button" class="btn btn-sm btn-danger position-absolute top-0 end-0 m-1 rounded-circle" @click="onRemovePicture(pic)">
                <i class="bi bi-x"></i>
              </button>
            </div>
          </div>
          <template v-if="canManage">
            <hr>
            <label class="form-label fw-semibold">Добавить фотографии</label>
            <input class="form-control mb-2" type="file" accept="image/*" multiple ref="pictureInput" @change="onFilesChange" />
            <div v-if="pendingUrls.length" class="d-flex gap-2 flex-wrap mt-3">
              <img v-for="(url, i) in pendingUrls" :key="i" :src="url" class="rounded shadow-sm" style="max-height: 80px;" alt="">
            </div>
          </template>
        </div>
        <div class="modal-footer bg-light">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
          <button v-if="canManage" type="button" class="btn btn-primary" @click="onUpload" :disabled="!pendingUrls.length">
            <i class="bi bi-upload me-1"></i>Загрузить
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
