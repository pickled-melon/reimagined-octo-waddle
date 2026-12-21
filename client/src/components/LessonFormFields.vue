<script setup>
import { computed } from 'vue';

const props = defineProps({
  workloads: { type: Array, default: () => [] },
  classrooms: { type: Array, default: () => [] },
  bells: { type: Array, default: () => [] },
  weekDays: { type: Array, required: true },
  inline: { type: Boolean, default: false },
});

const model = defineModel({ type: Object, required: true });

const selectedWorkload = computed(() =>
  props.workloads.find(w => w.id === model.value.workload) || null
);

function fieldClass(md) {
  return props.inline ? `col-md-${md}` : 'mb-3';
}

function workloadLabel(w) {
  return w.study_group_display && w.subject_display
    ? `${w.study_group_display} — ${w.subject_display}`
    : `Нагрузка #${w.id}`;
}

function bellLabel(b) {
  return `${b.lesson_number}-й урок`;
}
</script>

<template>
  <div :class="inline ? 'row g-3 align-items-end' : ''">
    <div :class="fieldClass(2)">
      <label class="form-label">День</label>
      <select class="form-select" v-model="model.week_day" required>
        <option v-for="d in weekDays" :key="d.value" :value="d.value">{{ d.label }}</option>
      </select>
    </div>
    <div :class="fieldClass(4)">
      <label class="form-label">Нагрузка</label>
      <select class="form-select" v-model="model.workload" required :disabled="workloads.length === 0">
        <option v-if="workloads.length === 0" :value="model.workload">Загрузка...</option>
        <option v-for="w in workloads" :key="w.id" :value="w.id">{{ workloadLabel(w) }}</option>
      </select>
    </div>
    <div :class="fieldClass(3)">
      <label class="form-label">Кабинет</label>
      <select class="form-select" v-model="model.classroom" required :disabled="classrooms.length === 0">
        <option v-if="classrooms.length === 0" :value="model.classroom">Загрузка...</option>
        <option v-for="c in classrooms" :key="c.id" :value="c.id">Каб. {{ c.number }}</option>
      </select>
    </div>
    <div :class="fieldClass(2)">
      <label class="form-label">Слот</label>
      <select class="form-select" v-model="model.bell_schedule" required :disabled="bells.length === 0">
        <option v-if="bells.length === 0" :value="model.bell_schedule">Загрузка...</option>
        <option v-for="b in bells" :key="b.id" :value="b.id">{{ bellLabel(b) }}</option>
      </select>
    </div>
    <slot v-if="inline" />
  </div>

  <div v-if="selectedWorkload" :class="inline ? 'row g-3 mt-1' : 'row g-3 mb-3'">
    <div class="col-md-4">
      <label class="form-label text-muted small mb-0">Учитель</label>
      <div class="form-control-plaintext py-0">{{ selectedWorkload.teacher_display }}</div>
    </div>
    <div class="col-md-4">
      <label class="form-label text-muted small mb-0">Класс</label>
      <div class="form-control-plaintext py-0">{{ selectedWorkload.study_group_display }}</div>
    </div>
    <div class="col-md-4">
      <label class="form-label text-muted small mb-0">Предмет</label>
      <div class="form-control-plaintext py-0">{{ selectedWorkload.subject_display }}</div>
    </div>
  </div>
</template>
