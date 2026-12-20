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
} = useCrud('/api/study-groups/');

const groupStatsConfig = [
  { key: 'count', label: 'Всего групп' },
  { key: 'total_students', label: 'Всего учеников' },
  { key: 'avg_students', label: 'Ср. учеников', format: 'float' },
];

const studyYears = ref([]);
const itemToAdd = ref({});
const itemToEdit = ref({});

async function onAdd() {
  await createItem({
    ...itemToAdd.value,
    enrollment_year: itemToAdd.value.enrollment_year || null,
  });
  itemToAdd.value = {};
}

function onEditClick(item) {
  itemToEdit.value = { ...item };
}

async function onUpdate() {
  await updateItem(itemToEdit.value.id, {
    students_count: itemToEdit.value.students_count,
    letter: itemToEdit.value.letter,
    enrollment_year: itemToEdit.value.enrollment_year || null,
  }, { method: 'patch' });
}

async function onDeleteGroup(item) {
  await onRemove(item.id, `Удалить "${item.name}"?`);
}

function loadBarClass(percent) {
  if (percent > 100) return 'bg-danger';
  if (percent >= 85) return 'bg-warning';
  if (percent > 0) return 'bg-success';
  return 'bg-secondary';
}

onBeforeMount(async () => {
  await fetchUsers();
  studyYears.value = await getAll('/api/study-years/');
  await fetchData(1);
  await fetchStats();
});
</script>

<template>
  <CrudPage
    title="Учебные группы"
    icon="bi-people"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="groupStatsConfig"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #form>
      <FormCard title="Добавить" @submit="onAdd">
        <div class="row g-3 align-items-end">
          <div class="col-md-2">
            <label class="form-label">Кол-во человек</label>
            <input type="number" class="form-control" v-model="itemToAdd.students_count" required />
          </div>
          <div class="col-md-2">
            <label class="form-label">Литера</label>
            <input class="form-control" maxlength="1" v-model="itemToAdd.letter" required />
          </div>
          <div class="col-md-2">
            <label class="form-label">Год</label>
            <select class="form-select" v-model="itemToAdd.study_year" required :disabled="studyYears.length === 0">
              <option v-if="studyYears.length === 0" :value="itemToAdd.study_year">Загрузка...</option>
              <option v-for="y in studyYears" :key="y.id" :value="y.id">{{ y.year }}</option>
            </select>
          </div>
          <div class="col-md-2">
            <label class="form-label">Год набора</label>
            <input type="number" class="form-control" min="2000" max="2099" placeholder="2024" v-model="itemToAdd.enrollment_year" />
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
              <th>Название</th>
              <th>Человек</th>
              <th>Год</th>
              <th>Год набора</th>
              <th>План. нагрузка</th>
              <th>Автор</th>
              <th class="text-end">Действия</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.name }}</td>
              <td>{{ item.students_count }}</td>
              <td>{{ item.study_year }}</td>
              <td>
                <span v-if="item.enrollment_year">{{ item.enrollment_year }}</span>
                <span v-else class="text-muted">—</span>
              </td>
              <td style="min-width: 120px;">
                <div class="d-flex justify-content-between small mb-1">
                  <span>{{ item.total_hours }} / {{ item.max_weekly_hours }} ч.</span>
                  <span v-if="item.load_percent > 100" class="text-danger fw-bold">+{{ (item.load_percent - 100).toFixed(1) }}%</span>
                </div>
                <div class="progress" style="height: 4px;">
                  <div class="progress-bar" :class="loadBarClass(item.load_percent)" :style="{ width: Math.min(item.load_percent, 100) + '%' }"></div>
                </div>
              </td>
              <td class="text-muted"><i class="bi bi-person-circle me-1"></i>{{ item.user_display }}</td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editItemModal">
                  <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" @click="onDeleteGroup(item)">
                  <i class="bi bi-trash"></i>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <template #modals>
      <EditModal id="editItemModal" title="Редактировать" @save="onUpdate">
        <div class="mb-3">
          <label class="form-label">Кол-во человек</label>
          <input type="number" class="form-control" v-model="itemToEdit.students_count" />
        </div>
        <div class="mb-3">
          <label class="form-label">Литера</label>
          <input class="form-control" maxlength="1" v-model="itemToEdit.letter" />
        </div>
        <div class="mb-3">
          <label class="form-label">Год набора</label>
          <input type="number" class="form-control" min="2000" max="2099" placeholder="2024" v-model="itemToEdit.enrollment_year" />
        </div>
      </EditModal>
    </template>
  </CrudPage>
</template>
