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
} = useCrud('/api/user-subjects/');

const userSubjectStatsConfig = [
  { key: 'count', label: 'Всего связей' },
  { key: 'teachers_count', label: 'Учителей' },
  { key: 'subjects_count', label: 'Дисциплин' },
  { key: 'avg_subjects', label: 'Ср. дисциплин/учителя', format: 'float' },
];

const subjects = ref([]);
const profiles = ref([]);
const formLoading = ref(true);
const itemToAdd = ref({});
const itemToEdit = ref({});

function teacherLabel(profile) {
  return profile.user_display || profile.user;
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
    user: itemToEdit.value.user,
    subject: itemToEdit.value.subject,
  });
}

async function onDeleteUserSubject(item) {
  await onRemove(item.id, `Удалить "${item.user_display} — ${item.subject_display}"?`);
}

onBeforeMount(async () => {
  await fetchUsers();
  await Promise.all([
    getAll('/api/profile/').then(data => { profiles.value = data; }),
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
    title="Дисциплины учителей"
    icon="bi-person-badge"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="userSubjectStatsConfig"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #form>
      <FormCard title="Добавить" @submit="onAdd">
        <div class="row g-3 align-items-end">
          <div class="col-md-5">
            <label class="form-label">Учитель</label>
            <select class="form-select" v-model="itemToAdd.user" required :disabled="profiles.length === 0">
              <option v-if="profiles.length === 0" :value="itemToAdd.user">Загрузка...</option>
              <option v-for="p in profiles" :key="p.id" :value="p.user">{{ teacherLabel(p) }}</option>
            </select>
          </div>
          <div class="col-md-5">
            <label class="form-label">Дисциплина</label>
            <select class="form-select" v-model="itemToAdd.subject" required :disabled="subjects.length === 0">
              <option v-if="subjects.length === 0" :value="itemToAdd.subject">Загрузка...</option>
              <option v-for="s in subjects" :key="s.id" :value="s.id">{{ s.title }}</option>
            </select>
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
              <th>Учитель</th>
              <th>Дисциплина</th>
              <th>Нагрузка</th>
              <th>Автор записи</th>
              <th class="text-end">Действия</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.user_display }}</td>
              <td>{{ item.subject_display }}</td>
              <td>
                <div class="d-flex gap-2">
                  <span class="badge text-bg-light border">
                    <i class="bi bi-clock me-1"></i>{{ item.assigned_hours }} ч.
                  </span>
                  <span class="badge text-bg-light border">
                    <i class="bi bi-people me-1"></i>{{ item.assigned_groups }} кл.
                  </span>
                </div>
              </td>
              <td class="text-muted"><i class="bi bi-person-circle me-1"></i>{{ item.creator_display }}</td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" @click="onEditClick(item)" data-bs-toggle="modal" data-bs-target="#editItemModal">
                  <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" @click="onDeleteUserSubject(item)">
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
          <label class="form-label">Учитель</label>
          <select class="form-select" v-model="itemToEdit.user">
            <option v-for="p in profiles" :key="p.id" :value="p.user">{{ teacherLabel(p) }}</option>
          </select>
        </div>
        <div class="mb-3">
          <label class="form-label">Дисциплина</label>
          <select class="form-select" v-model="itemToEdit.subject">
            <option v-for="s in subjects" :key="s.id" :value="s.id">{{ s.title }}</option>
          </select>
        </div>
      </EditModal>
    </template>
  </CrudPage>
</template>
