<script setup>
defineProps({
  id: { type: String, required: true },
  title: { type: String, required: true },
  loading: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  size: { type: String, default: '' },
});

defineEmits(['save']);
</script>

<template>
  <div class="modal fade" :id="id" tabindex="-1">
    <div class="modal-dialog modal-dialog-centered" :class="size">
      <div class="modal-content border-0 shadow">
        <div class="modal-header bg-light">
          <h5 class="modal-title">{{ title }}</h5>
          <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
        </div>
        <div class="modal-body">
          <div v-if="loading" class="d-flex justify-content-center py-4">
            <div class="spinner-border text-primary"></div>
          </div>
          <slot v-else />
        </div>
        <div class="modal-footer bg-light">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Отмена</button>
          <button type="button" class="btn btn-primary" data-bs-dismiss="modal" :disabled="loading || disabled" @click="$emit('save')">Сохранить</button>
        </div>
      </div>
    </div>
  </div>
</template>
