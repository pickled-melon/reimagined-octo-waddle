<script setup>
import { ref, onBeforeMount } from 'vue';
import { useCrud } from '@/composables/useCrud';
import CrudPage from '@/components/CrudPage.vue';
import FormCard from '@/components/FormCard.vue';
import EditModal from '@/components/EditModal.vue';

const {
  items, totalCount, currentPage, pageSize, stats,
  users, selectedUserId, canManage, fetchUsers, fetchData, fetchStats,
  createItem, updateItem, onRemove
} = useCrud('/api/study-years/');

const studyYearStatsConfig = [
  { key: 'count', label: 'Всего параллелей' },
  { key: 'avg_weekly', label: 'Ср. макс. нед.' },
  { key: 'avg_daily', label: 'Ср. макс. днев.' },
  { key: 'avg_groups', label: 'Ср. классов на параллель' },
];

const studyYearToAdd = ref({});
const studyYearToEdit = ref({});

async function onStudyYearAdd() {
  await createItem({ ...studyYearToAdd.value });
  studyYearToAdd.value = {};
}

function onStudyYearEditClick(item) {
  studyYearToEdit.value = { ...item };
}

async function onUpdateStudyYear() {
  await updateItem(studyYearToEdit.value.id, {
    year: studyYearToEdit.value.year,
    max_weekly_hours: studyYearToEdit.value.max_weekly_hours,
    max_daily_hours: studyYearToEdit.value.max_daily_hours,
  });
}

async function onDeleteYear(item) {
  await onRemove(item.id, `Удалить ${item.year} класс?`);
}

onBeforeMount(async () => {
  await fetchUsers();
  await fetchData(1);
  await fetchStats();
});
</script>

<template>
  <CrudPage
    title="Годы обучения"
    icon="bi-calendar"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="studyYearStatsConfig"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #form>
      <FormCard title="Добавить год" @submit="onStudyYearAdd">
        <div class="row g-3 align-items-end">
          <div class="col-md-3">
            <label class="form-label">Год</label>
            <input type="number" class="form-control" v-model="studyYearToAdd.year" min="1" max="11" required />
          </div>
          <div class="col-md-4">
            <label class="form-label">Макс. недельная нагрузка</label>
            <input type="number" class="form-control" v-model="studyYearToAdd.max_weekly_hours" required />
          </div>
          <div class="col-md-3">
            <label class="form-label">Макс. дневная нагрузка</label>
            <input type="number" class="form-control" v-model="studyYearToAdd.max_daily_hours" required />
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
              <th>Классов</th>
              <th>Ср. учеников</th>
              <th>Ср. трудность</th>
              <th>В неделю</th>
              <th>В день</th>
              <th>Автор</th>
              <th class="text-end">Действия</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="items.length === 0">
              <td colspan="8" class="text-center text-muted py-4">Годов обучения пока нет</td>
            </tr>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.year }} класс</td>
              <td>{{ item.groups_count }}</td>
              <td>{{ item.avg_students }} чел.</td>
              <td>{{ item.avg_difficulty ? item.avg_difficulty.toFixed(1) : '—' }}</td>
              <td><strong>{{ item.max_weekly_hours }}</strong> ч.</td>
              <td><strong>{{ item.max_daily_hours }}</strong> ч.</td>
              <td class="text-muted">{{ item.user_display }}</td>
              <td class="text-end">
                <template v-if="canManage">
                  <button class="btn btn-sm btn-outline-primary me-1" @click="onStudyYearEditClick(item)" data-bs-toggle="modal" data-bs-target="#editStudyYearModal">
                    <i class="bi bi-pencil"></i>
                  </button>
                  <button class="btn btn-sm btn-outline-danger" @click="onDeleteYear(item)">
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
      <EditModal id="editStudyYearModal" title="Редактировать" @save="onUpdateStudyYear">
        <div class="mb-3">
          <label class="form-label">Год</label>
          <input type="number" class="form-control" v-model="studyYearToEdit.year" />
        </div>
        <div class="mb-3">
          <label class="form-label">Макс. недельная</label>
          <input type="number" class="form-control" v-model="studyYearToEdit.max_weekly_hours" />
        </div>
        <div class="mb-3">
          <label class="form-label">Макс. дневная</label>
          <input type="number" class="form-control" v-model="studyYearToEdit.max_daily_hours" />
        </div>
      </EditModal>
    </template>
  </CrudPage>
</template>
