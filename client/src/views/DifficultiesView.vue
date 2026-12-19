<script setup>
import { ref, onBeforeMount } from 'vue';
import { useCrud } from '@/composables/useCrud';
import { getAll } from '@/api';
import CrudPage from '@/components/CrudPage.vue';
import FormCard from '@/components/FormCard.vue';
import EditModal from '@/components/EditModal.vue';

const {
  items, totalCount, currentPage, pageSize, stats,
  users, selectedUserId, fetchUsers, fetchData, fetchStats,
  createItem, updateItem, onRemove
} = useCrud('/api/difficulties/');

const difficultyStatsConfig = [
  { key: 'count', label: 'Всего оценок' },
  { key: 'avg', label: 'Ср. балл', format: 'float' },
  { key: 'max', label: 'Макс. балл' },
  { key: 'hard_count', label: 'Сложных' },
  { key: 'easy_count', label: 'Легких' },
];

const subjects = ref([]);
const studyYears = ref([]);
const formLoading = ref(true);
const itemToAdd = ref({});
const itemToEdit = ref({});

async function loadOptions() {
  [subjects.value, studyYears.value] = await Promise.all([
    getAll('/api/subjects/'),
    getAll('/api/study-years/'),
  ]);
  formLoading.value = false;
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
    study_year: itemToEdit.value.study_year,
    subject: itemToEdit.value.subject,
    points: itemToEdit.value.points,
  });
}

async function onDeleteDifficulty(item) {
  await onRemove(item.id, `Удалить "${item.subject_display} — ${item.study_year_display} класс"?`);
}

function categoryBadgeClass(category) {
  if (category === 'Высокая') return 'text-bg-danger';
  if (category === 'Средняя') return 'text-bg-warning';
  return 'text-bg-success';
}

onBeforeMount(async () => {
  await fetchUsers();
  await loadOptions().catch(() => { formLoading.value = false; });
  await fetchData(1);
  await fetchStats();
});
</script>

<template>
  <CrudPage
    title="Трудности"
    icon="bi-bar-chart"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="difficultyStatsConfig"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #form>
      <FormCard title="Добавить" @submit="onAdd">
        <div class="row g-3 align-items-end">
          <div class="col-md-4">
            <label class="form-label">Год обучения</label>
            <select class="form-select" v-model="itemToAdd.study_year" required :disabled="studyYears.length === 0">
              <option disabled v-if="studyYears.length === 0">Загрузка...</option>
              <option v-for="y in studyYears" :key="y.id" :value="y.id">{{ y.year }}</option>
            </select>
          </div>
          <div class="col-md-4">
            <label class="form-label">Дисциплина</label>
            <select class="form-select" v-model="itemToAdd.subject" required :disabled="subjects.length === 0">
              <option disabled v-if="subjects.length === 0">Загрузка...</option>
              <option v-for="s in subjects" :key="s.id" :value="s.id">{{ s.title }}</option>
            </select>
          </div>
          <div class="col-md-2">
            <label class="form-label">Баллы</label>
            <input type="number" class="form-control" v-model="itemToAdd.points" min="1" required />
          </div>
          <div class="col-md-2">
            <button class="btn btn-primary w-100"><i class="bi bi-plus-lg me-1"></i>Добавить</button>
          </div>
        </div>
      </FormCard>
    </template>

    <template #content>
      <div class="card shadow-sm border-0 overflow-hidden">
        <table class="table table-hover align-middle mb-0 bg-white">
          <thead class="table-light sticky-top">
            <tr>
              <th>Год</th>
              <th>Дисциплина</th>
              <th>Баллы</th>
              <th>Категория</th>
              <th>Автор</th>
              <th class="text-end">Действия</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.study_year_display }} класс</td>
              <td>{{ item.subject_display }}</td>
              <td><strong>{{ item.points }}</strong></td>
              <td>
                <span class="badge rounded-pill" :class="categoryBadgeClass(item.category)">
                  {{ item.category }}
                </span>
              </td>
              <td class="text-muted"><i class="bi bi-person-circle me-1"></i>{{ item.user_display }}</td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editItemModal">
                  <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" @click="onDeleteDifficulty(item)">
                  <i class="bi bi-trash"></i>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <template #modals>
      <EditModal id="editItemModal" title="Редактировать" :loading="formLoading" @save="onUpdate">
        <div class="mb-3">
          <label class="form-label">Год обучения</label>
          <select class="form-select" v-model="itemToEdit.study_year">
            <option v-for="y in studyYears" :key="y.id" :value="y.id">{{ y.year }}</option>
          </select>
        </div>
        <div class="mb-3">
          <label class="form-label">Дисциплина</label>
          <select class="form-select" v-model="itemToEdit.subject">
            <option v-for="s in subjects" :key="s.id" :value="s.id">{{ s.title }}</option>
          </select>
        </div>
        <div class="mb-3">
          <label class="form-label">Баллы</label>
          <input type="number" class="form-control" v-model="itemToEdit.points" />
        </div>
      </EditModal>
    </template>
  </CrudPage>
</template>
