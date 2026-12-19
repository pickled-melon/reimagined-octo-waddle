<script setup>
import { computed } from 'vue';
import { storeToRefs } from 'pinia';
import Pagination from '@/components/Pagination.vue';
import useProfileStore from '@/stores/profileStore';

const props = defineProps({
  title: { type: String, required: true },
  icon: { type: String, required: true },
  totalCount: { type: Number, required: true },
  currentPage: { type: Number, required: true },
  pageSize: { type: Number, required: true },
  users: { type: Array, default: () => [] },
  selectedUserId: { type: [String, Number], default: "" },
  showFilter: { type: Boolean, default: true },
  stats: { type: Object, default: null },
  statsConfig: { type: Array, default: null }
});

const emit = defineEmits(['update:selectedUserId', 'update:currentPage']);

const profileStore = useProfileStore();
const { userRole, isSuperuser: storeIsSuperuser } = storeToRefs(profileStore);

const canManage = computed(() =>
  storeIsSuperuser.value || userRole.value === 1
);

function userLabel(u) {
  const last = (u.last_name || '').trim();
  const first = (u.first_name || '').trim();
  const patr = (u.profile__patronymic_name || '').trim();
  if (!last && !first) return u.username;
  const initials = [first ? first[0] + '.' : '', patr ? patr[0] + '.' : '']
    .filter(Boolean).join('');
  return [last, initials].filter(Boolean).join(' ');
}

const displayStats = computed(() => {
  if (!props.stats || !props.statsConfig) return [];
  return props.statsConfig.filter(item =>
    props.stats[item.key] !== null && props.stats[item.key] !== undefined
  );
});

function formatStat(value, format) {
  if (value === null || value === undefined) return '—';
  if (format === 'float') return Number(value).toFixed(1);
  if (format === 'int') return parseInt(value, 10);
  if (typeof value === 'number' && !Number.isInteger(value)) return value.toFixed(1);
  return value;
}
</script>

<template>
  <div class="page-grid">
    <div class="top-panel">
      <div class="d-flex align-items-center justify-content-between mb-3 flex-wrap gap-3">
        <div class="d-flex align-items-center gap-3 flex-wrap">
          <h1 class="h3 mb-0"><i :class="['bi', icon, 'me-2']"></i>{{ title }}</h1>

          <div v-if="stats && displayStats.length" class="d-flex gap-3 text-muted small border-start ps-3 flex-wrap">
            <span v-for="item in displayStats" :key="item.key">
              {{ item.label }}: <strong>{{ formatStat(stats[item.key], item.format) }}{{ item.suffix ? ' ' + item.suffix : '' }}</strong>
            </span>
          </div>
        </div>

        <div class="d-flex gap-3 align-items-center">
          <div v-if="canManage && showFilter" class="d-flex align-items-center gap-2">
            <label class="form-label mb-0 fw-semibold text-muted">Фильтр по автору:</label>
            <select
              :value="selectedUserId"
              @change="emit('update:selectedUserId', $event.target.value)"
              class="form-select border-primary"
              style="width: 200px;"
            >
              <option value="">Все пользователи</option>
              <option v-for="u in users" :key="u.id" :value="u.id">{{ userLabel(u) }}</option>
            </select>
          </div>
          <slot name="header-actions"></slot>
        </div>
      </div>

      <slot v-if="canManage" name="form"></slot>
    </div>

    <div class="scroll-area">
      <slot name="content"></slot>
    </div>

    <div class="bottom-panel mt-3">
      <Pagination
        :current="currentPage"
        :total="totalCount"
        :page-size="pageSize"
        @update:current="emit('update:currentPage', $event)"
      />
    </div>

    <slot name="modals"></slot>
  </div>
</template>

<style scoped>
.page-grid {
  display: grid;
  grid-template-rows: auto 1fr auto;
  height: 100%;
  padding: 1.5rem;
  overflow: hidden;
}

.scroll-area {
  overflow-y: auto;
  overflow-x: hidden;
  padding-right: 4px;
}
</style>

1. Убери зависимость цвета прогрессбара, пусть он будет всегда синий
2. Вместо План / Факт, сделай Факт / План
3. Убери цифры и смайлики справа над прогрессбаром

1. Полностью убери флаг контрольная везде

1. В таблице "Расписание" убери отображение времени в столбце "Слот"

1. В таблице "Профили" убери выделение цветом в столбце "Роль"

1. Когда идёт загрузка в выпадающих списках, то вместо затемнения серым сделай так, чтобы писалось "Загрузка..."

1. А у нас нагрузка в таблице "Дисциплины учителей" правильно считается?