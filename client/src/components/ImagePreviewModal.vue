<script setup>
defineProps({
  id: { type: String, required: true },
  url: { type: String, default: '' },
});
</script>

<template>
  <div class="modal fade" :id="id" tabindex="-1">
    <div class="modal-dialog modal-dialog-centered modal-lg">
      <div class="modal-content border-0 shadow-lg">
        <div class="modal-header border-0">
          <h5 class="modal-title">Просмотр</h5>
          <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
        </div>
        <div class="modal-body text-center pb-4">
          <img :src="url" class="img-fluid rounded" style="max-height: 75vh;" alt="">
        </div>
      </div>
    </div>
  </div>
</template>
