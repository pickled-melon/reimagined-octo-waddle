<script setup>
import { ref, computed, onBeforeMount } from 'vue';
import { storeToRefs } from 'pinia';
import useProfileStore from '@/stores/profileStore';
import { useCrud } from '@/composables/useCrud';
import { getAll } from '@/api';
import CrudPage from '@/components/CrudPage.vue';
import FormCard from '@/components/FormCard.vue';
import EditModal from '@/components/EditModal.vue';

const {
  items, totalCount, currentPage, pageSize, stats, filters,
  users, selectedUserId, isSuperuser, fetchUsers, fetchData, fetchStats,
  createItem, updateItem, onRemove
} = useCrud('/api/lessons/');

const hasActiveFilter = computed(() => Object.keys(filters.value).length > 0);

const { userRole } = storeToRefs(useProfileStore());

const canExport = computed(() =>
  isSuperuser.value || userRole.value === 1
);

const exportUrl = computed(() => {
  const params = new URLSearchParams();

  Object.entries(filters.value || {}).forEach(([key, value]) => {
    if (value !== '' && value !== null && value !== undefined) {
      params.append(key, value);
    }
  });

  if (selectedUserId.value) params.append('user', selectedUserId.value);

  const qs = params.toString();

  return `/api/lessons/export/${qs ? `?${qs}` : ''}`;
});

function resetFilters() {
  filters.value = {};
}

function setColumnFilter(key, value) {
  const next = { ...filters.value };
  if (value === '') {
    delete next[key];
  } else {
    next[key] = Number(value);
  }
  filters.value = next;
}

const lessonStatsConfig = [
  { key: 'count', label: 'Всего уроков' },
  { key: 'teacher_conflicts', label: 'Конфликты учителей' },
  { key: 'group_conflicts', label: 'Конфликты классов' },
];

const workloads = ref([]);
const classrooms = ref([]);
const bells = ref([]);
const profiles = ref([]);
const groups = ref([]);
const subjects = ref([]);
const formLoading = ref(true);
const itemToAdd = ref({});
const itemToEdit = ref({});

const workloadMap = computed(() => {
  const map = {};
  for (const w of workloads.value) map[w.id] = w;
  return map;
});

const selectedWorkloadAdd = computed(() => workloadMap.value[itemToAdd.value.workload] || null);
const selectedWorkloadEdit = computed(() => workloadMap.value[itemToEdit.value.workload] || null);

const WEEK_DAYS = [
  { value: 1, label: 'Пн' }, { value: 2, label: 'Вт' }, { value: 3, label: 'Ср' },
  { value: 4, label: 'Чт' }, { value: 5, label: 'Пт' }, { value: 6, label: 'Сб' },
];

function workloadLabel(w) {
  return w.study_group_display && w.subject_display
    ? `${w.study_group_display} — ${w.subject_display}`
    : `Нагрузка #${w.id}`;
}

function bellLabel(b) {
  return `${b.lesson_number}-й урок`;
}

async function onAdd() {
  await createItem({ ...itemToAdd.value });
  itemToAdd.value = {};
}

function onEditClick(item) {
  itemToEdit.value = { ...item };
}

async function onUpdate() {
  await updateItem(itemToEdit.value.id, {
    week_day: itemToEdit.value.week_day,
    workload: itemToEdit.value.workload,
    classroom: itemToEdit.value.classroom,
    bell_schedule: itemToEdit.value.bell_schedule,
  });
}

async function onDeleteLesson(item) {
  await onRemove(item.id, `Удалить занятие "${item.workload_display}"?`);
}

onBeforeMount(async () => {
  await fetchUsers();
  await Promise.all([
    getAll('/api/workloads/').then(data => { workloads.value = data; }),
    getAll('/api/classrooms/').then(data => { classrooms.value = data; }),
    getAll('/api/bell-schedules/').then(data => { bells.value = data; }),
    getAll('/api/profile/').then(data => { profiles.value = data; }),
    getAll('/api/study-groups/').then(data => { groups.value = data; }),
    getAll('/api/subjects/').then(data => { subjects.value = data; }),
  ]).finally(() => {
    formLoading.value = false;
  });
  await fetchData(1);
  await fetchStats();
});
</script>

<template>
  <CrudPage
    title="Расписание"
    icon="bi-grid-3x3"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="lessonStatsConfig"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #header-actions>
      <a
        v-if="canExport"
        :href="exportUrl"
        target="_blank"
        rel="noopener"
        class="btn btn-success btn-sm me-2"
      >
        <i class="bi bi-file-earmark-excel me-1"></i>Выгрузить в Excel
      </a>
    </template>

    <template #form>
      <FormCard title="Добавить занятие" @submit="onAdd">
        <div class="row g-3 align-items-end">
          <div class="col-md-2">
            <label class="form-label">День</label>
            <select class="form-select" v-model="itemToAdd.week_day" required>
              <option v-for="d in WEEK_DAYS" :key="d.value" :value="d.value">{{ d.label }}</option>
            </select>
          </div>
          <div class="col-md-4">
            <label class="form-label">Нагрузка</label>
            <select class="form-select" v-model="itemToAdd.workload" required :disabled="workloads.length === 0">
              <option v-if="workloads.length === 0" :value="itemToAdd.workload">Загрузка...</option>
              <option v-for="w in workloads" :key="w.id" :value="w.id">{{ workloadLabel(w) }}</option>
            </select>
          </div>
          <div class="col-md-3">
            <label class="form-label">Кабинет</label>
            <select class="form-select" v-model="itemToAdd.classroom" required :disabled="classrooms.length === 0">
              <option v-if="classrooms.length === 0" :value="itemToAdd.classroom">Загрузка...</option>
              <option v-for="c in classrooms" :key="c.id" :value="c.id">Каб. {{ c.number }}</option>
            </select>
          </div>
          <div class="col-md-2">
            <label class="form-label">Слот</label>
            <select class="form-select" v-model="itemToAdd.bell_schedule" required :disabled="bells.length === 0">
              <option v-if="bells.length === 0" :value="itemToAdd.bell_schedule">Загрузка...</option>
              <option v-for="b in bells" :key="b.id" :value="b.id">{{ bellLabel(b) }}</option>
            </select>
          </div>
          <div class="col-md-1">
            <button class="btn btn-primary w-100"><i class="bi bi-plus-lg"></i></button>
          </div>
        </div>
        <div v-if="selectedWorkloadAdd" class="row g-3 mt-1">
          <div class="col-md-4">
            <label class="form-label text-muted small mb-0">Учитель</label>
            <div class="form-control-plaintext py-0">{{ selectedWorkloadAdd.teacher_display }}</div>
          </div>
          <div class="col-md-4">
            <label class="form-label text-muted small mb-0">Класс</label>
            <div class="form-control-plaintext py-0">{{ selectedWorkloadAdd.study_group_display }}</div>
          </div>
          <div class="col-md-4">
            <label class="form-label text-muted small mb-0">Предмет</label>
            <div class="form-control-plaintext py-0">{{ selectedWorkloadAdd.subject_display }}</div>
          </div>
        </div>
      </FormCard>
    </template>

    <template #content>
      <div class="card shadow-sm border-0 overflow-hidden">
        <table class="table table-hover align-middle mb-0 bg-white">
          <thead class="table-light sticky-top">
            <tr>
              <th>День</th>
              <th>Слот</th>
              <th>Класс</th>
              <th>Предмет</th>
              <th>Учитель</th>
              <th>Кабинет</th>
              <th>Автор</th>
              <th class="text-end">Действия</th>
            </tr>
            <tr>
              <th>
                <select class="form-select form-select-sm" :value="filters.week_day || ''" @change="setColumnFilter('week_day', $event.target.value)">
                  <option value="">Все</option>
                  <option v-for="d in WEEK_DAYS" :key="d.value" :value="d.value">{{ d.label }}</option>
                </select>
              </th>
              <th></th>
              <th>
                <select class="form-select form-select-sm" :disabled="groups.length === 0" :value="filters.group || ''" @change="setColumnFilter('group', $event.target.value)">
                  <option v-if="groups.length === 0" :value="filters.group || ''">Загрузка...</option>
                  <option v-else value="">Все</option>
                  <option v-for="g in groups" :key="g.id" :value="g.id">{{ g.name }}</option>
                </select>
              </th>
              <th>
                <select class="form-select form-select-sm" :disabled="subjects.length === 0" :value="filters.subject || ''" @change="setColumnFilter('subject', $event.target.value)">
                  <option v-if="subjects.length === 0" :value="filters.subject || ''">Загрузка...</option>
                  <option v-else value="">Все</option>
                  <option v-for="s in subjects" :key="s.id" :value="s.id">{{ s.title }}</option>
                </select>
              </th>
              <th>
                <select class="form-select form-select-sm" :disabled="profiles.length === 0" :value="filters.teacher || ''" @change="setColumnFilter('teacher', $event.target.value)">
                  <option v-if="profiles.length === 0" :value="filters.teacher || ''">Загрузка...</option>
                  <option v-else value="">Все</option>
                  <option v-for="p in profiles" :key="p.id" :value="p.user">{{ p.user_display }}</option>
                </select>
              </th>
              <th>
                <select class="form-select form-select-sm" :disabled="classrooms.length === 0" :value="filters.classroom || ''" @change="setColumnFilter('classroom', $event.target.value)">
                  <option v-if="classrooms.length === 0" :value="filters.classroom || ''">Загрузка...</option>
                  <option v-else value="">Все</option>
                  <option v-for="c in classrooms" :key="c.id" :value="c.id">Каб. {{ c.number }}</option>
                </select>
              </th>
              <th></th>
              <th class="text-end">
                <button class="btn btn-sm btn-outline-secondary" :disabled="!hasActiveFilter" @click="resetFilters">Сброс</button>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.week_day_display }}</td>
              <td>{{ item.bell_schedule_display }}</td>
              <td>{{ item.study_group_display }}</td>
              <td>{{ item.subject_display }}</td>
              <td>{{ item.teacher_display }}</td>
              <td>Каб. {{ item.classroom_display }}</td>
              <td class="text-muted">{{ item.user_display }}</td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editItemModal">
                  <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" @click="onDeleteLesson(item)">
                  <i class="bi bi-trash"></i>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <template #modals>
      <EditModal id="editItemModal" title="Редактировать занятие" :loading="formLoading" @save="onUpdate">
        <div class="mb-3">
          <label class="form-label">День</label>
          <select class="form-select" v-model="itemToEdit.week_day">
            <option v-for="d in WEEK_DAYS" :key="d.value" :value="d.value">{{ d.label }}</option>
          </select>
        </div>
        <div class="mb-3">
          <label class="form-label">Нагрузка</label>
          <select class="form-select" v-model="itemToEdit.workload">
            <option v-for="w in workloads" :key="w.id" :value="w.id">{{ workloadLabel(w) }}</option>
          </select>
          <div v-if="selectedWorkloadEdit" class="row g-3 mt-1">
            <div class="col-md-4">
              <label class="form-label text-muted small mb-0">Учитель</label>
              <div class="form-control-plaintext py-0">{{ selectedWorkloadEdit.teacher_display }}</div>
            </div>
            <div class="col-md-4">
              <label class="form-label text-muted small mb-0">Класс</label>
              <div class="form-control-plaintext py-0">{{ selectedWorkloadEdit.study_group_display }}</div>
            </div>
            <div class="col-md-4">
              <label class="form-label text-muted small mb-0">Предмет</label>
              <div class="form-control-plaintext py-0">{{ selectedWorkloadEdit.subject_display }}</div>
            </div>
          </div>
        </div>
        <div class="mb-3">
          <label class="form-label">Кабинет</label>
          <select class="form-select" v-model="itemToEdit.classroom">
            <option v-for="c in classrooms" :key="c.id" :value="c.id">Каб. {{ c.number }}</option>
          </select>
        </div>
        <div class="mb-3">
          <label class="form-label">Слот</label>
          <select class="form-select" v-model="itemToEdit.bell_schedule">
            <option v-for="b in bells" :key="b.id" :value="b.id">{{ bellLabel(b) }}</option>
          </select>
        </div>
      </EditModal>
    </template>
  </CrudPage>
</template>
