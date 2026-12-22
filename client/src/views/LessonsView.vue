<script setup>
import { ref, computed, onBeforeMount } from 'vue';
import { useCrud } from '@/composables/useCrud';
import { getAll } from '@/api';
import CrudPage from '@/components/CrudPage.vue';
import FormCard from '@/components/FormCard.vue';
import EditModal from '@/components/EditModal.vue';
import LessonFormFields from '@/components/LessonFormFields.vue';

const {
  items, totalCount, currentPage, pageSize, stats, filters, canManage,
  users, selectedUserId, fetchUsers, fetchData, fetchStats,
  createItem, updateItem, onRemove
} = useCrud('/api/lessons/');

const hasActiveFilter = computed(() => Object.keys(filters.value).length > 0);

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
];

const workloads = ref([]);
const classrooms = ref([]);
const bells = ref([]);
const profiles = ref([]);
const groups = ref([]);
const subjects = ref([]);
const itemToAdd = ref({});
const itemToEdit = ref({});

const WEEK_DAYS = [
  { value: 1, label: 'Пн' }, { value: 2, label: 'Вт' }, { value: 3, label: 'Ср' },
  { value: 4, label: 'Чт' }, { value: 5, label: 'Пт' }, { value: 6, label: 'Сб' },
];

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
  [workloads.value, classrooms.value, bells.value, profiles.value, groups.value, subjects.value] =
    await Promise.all([
      getAll('/api/workloads/'),
      getAll('/api/classrooms/'),
      getAll('/api/bell-schedules/'),
      getAll('/api/profile/'),
      getAll('/api/study-groups/'),
      getAll('/api/subjects/'),
    ]);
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
        v-if="canManage"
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
        <LessonFormFields
          v-model="itemToAdd"
          :workloads="workloads"
          :classrooms="classrooms"
          :bells="bells"
          :week-days="WEEK_DAYS"
          inline
        >
          <div class="col-md-1">
            <button class="btn btn-primary w-100"><i class="bi bi-plus-lg"></i></button>
          </div>
        </LessonFormFields>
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
            <tr v-if="items.length === 0">
              <td colspan="8" class="text-center text-muted py-4">Занятий пока нет</td>
            </tr>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.week_day_display }}</td>
              <td>{{ item.bell_schedule_display }}</td>
              <td>{{ item.study_group_display }}</td>
              <td>{{ item.subject_display }}</td>
              <td>{{ item.teacher_display }}</td>
              <td>Каб. {{ item.classroom_display }}</td>
              <td class="text-muted">{{ item.user_display }}</td>
              <td class="text-end">
                <template v-if="canManage">
                  <button class="btn btn-sm btn-outline-primary me-1" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editItemModal">
                    <i class="bi bi-pencil"></i>
                  </button>
                  <button class="btn btn-sm btn-outline-danger" @click="onDeleteLesson(item)">
                    <i class="bi bi-trash"></i>
                  </button>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <template #modals>
      <EditModal id="editItemModal" title="Редактировать занятие" @save="onUpdate">
        <LessonFormFields
          v-model="itemToEdit"
          :workloads="workloads"
          :classrooms="classrooms"
          :bells="bells"
          :week-days="WEEK_DAYS"
        />
      </EditModal>
    </template>
  </CrudPage>
</template>
