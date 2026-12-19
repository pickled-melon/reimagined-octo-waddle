<script setup>
defineProps({
  title: { type: String, required: true },
});

defineEmits(['submit']);
</script>

<template>
  <div class="card shadow-sm mb-3 border-0">
    <div class="card-header bg-white border-bottom-0 pt-3">
      <i class="bi bi-plus-circle me-2 text-primary"></i>{{ title }}
    </div>
    <div class="card-body">
      <form @submit.prevent="$emit('submit')">
        <slot />
      </form>
    </div>
  </div>
</template>
