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
} = useCrud('/api/bell-schedules/');

const bellStatsConfig = [
  { key: 'count', label: 'Всего слотов' },
  { key: 'avg_duration', label: 'Ср. длит.', suffix: 'мин.' },
  { key: 'total_lessons', label: 'Всего уроков' },
  { key: 'avg_lessons_per_slot', label: 'Ср. уроков/слот' },
];

const bellToAdd = ref({});
const bellToEdit = ref({});

async function onBellAdd() {
  await createItem({ ...bellToAdd.value });
  bellToAdd.value = {};
}

function onBellEditClick(item) {
  bellToEdit.value = { ...item };
}

async function onUpdateBell() {
  await updateItem(bellToEdit.value.id, {
    lesson_number: bellToEdit.value.lesson_number,
    start_time: bellToEdit.value.start_time,
    end_time: bellToEdit.value.end_time,
  });
}

async function onDeleteBell(item) {
  await onRemove(item.id, `Удалить ${item.lesson_number}-й урок?`);
}

onBeforeMount(async () => {
  await fetchUsers();
  await fetchData(1);
  await fetchStats();
});
</script>

<template>
  <CrudPage
    title="Расписание звонков"
    icon="bi-clock"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="bellStatsConfig"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #form>
      <FormCard title="Добавить звонок" @submit="onBellAdd">
        <div class="row g-3 align-items-end">
          <div class="col-md-2">
            <label class="form-label">№ урока</label>
            <input type="number" class="form-control" v-model="bellToAdd.lesson_number" required />
          </div>
          <div class="col-md-3">
            <label class="form-label">Начало</label>
            <input type="time" class="form-control" v-model="bellToAdd.start_time" required />
          </div>
          <div class="col-md-3">
            <label class="form-label">Конец</label>
            <input type="time" class="form-control" v-model="bellToAdd.end_time" required />
          </div>
          <div class="col-md-4">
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
              <th>№</th>
              <th>Начало</th>
              <th>Конец</th>
              <th>Длительность</th>
              <th>Нагрузка</th>
              <th>Автор</th>
              <th class="text-end">Действия</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="items.length === 0">
              <td colspan="7" class="text-center text-muted py-4">Звонков пока нет</td>
            </tr>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.lesson_number }}</td>
              <td>{{ item.start_time }}</td>
              <td>{{ item.end_time }}</td>
              <td>{{ item.duration_minutes }} мин.</td>
              <td>
                <span title="Количество уроков, идущих в это время">{{ item.lessons_count }} ур.</span>
              </td>
              <td class="text-muted">{{ item.user_display }}</td>
              <td class="text-end">
                <template v-if="canManage">
                  <button class="btn btn-sm btn-outline-primary me-1" @click="onBellEditClick(item)" data-bs-toggle="modal" data-bs-target="#editBellModal">
                    <i class="bi bi-pencil"></i>
                  </button>
                  <button class="btn btn-sm btn-outline-danger" @click="onDeleteBell(item)">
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
      <EditModal id="editBellModal" title="Редактировать" @save="onUpdateBell">
        <div class="mb-3">
          <label class="form-label">№ урока</label>
          <input type="number" class="form-control" v-model="bellToEdit.lesson_number" />
        </div>
        <div class="mb-3">
          <label class="form-label">Начало</label>
          <input type="time" class="form-control" v-model="bellToEdit.start_time" />
        </div>
        <div class="mb-3">
          <label class="form-label">Конец</label>
          <input type="time" class="form-control" v-model="bellToEdit.end_time" />
        </div>
      </EditModal>
    </template>
  </CrudPage>
</template>
