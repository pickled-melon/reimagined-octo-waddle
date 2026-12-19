<script setup>
import { ref, onBeforeMount } from 'vue';
import { useCrud } from '@/composables/useCrud';
import CrudPage from '@/components/CrudPage.vue';
import EditModal from '@/components/EditModal.vue';

const {
  items, totalCount, currentPage, pageSize, stats,
  users, selectedUserId, fetchUsers, fetchData, fetchStats, updateItem
} = useCrud('/api/profile/');

const profileStatsConfig = [
  { key: 'count', label: 'Всего' },
];

const profileToEdit = ref({});

const ROLES = [
  { value: 0, label: 'Не определена' },
  { value: 1, label: 'Методист' },
  { value: 3, label: 'Учитель' },
];

function onProfileEditClick(item) {
  profileToEdit.value = { ...item };
}

async function onUpdateProfile() {
  await updateItem(profileToEdit.value.id, {
    last_name: profileToEdit.value.last_name || '',
    first_name: profileToEdit.value.first_name || '',
    patronymic_name: profileToEdit.value.patronymic_name || '',
    role: profileToEdit.value.role,
  });
}

onBeforeMount(async () => {
  await fetchUsers();
  await fetchData(1);
  await fetchStats();
});
</script>

<template>
  <CrudPage
    title="Профили"
    icon="bi-person-circle"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="profileStatsConfig"
    :show-filter="false"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #form></template>

    <template #content>
      <div class="card shadow-sm border-0 overflow-hidden">
        <table class="table table-hover align-middle mb-0 bg-white">
          <thead class="table-light sticky-top">
            <tr>
              <th>Логин</th>
              <th>ФИО</th>
              <th>Роль</th>
              <th class="text-end">Действия</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold text-primary">{{ item.username }}</td>
              <td>{{ item.user_display }}</td>
              <td>
                <span class="badge rounded-pill" :class="item.role === 1 ? 'text-bg-success' : item.role === 3 ? 'text-bg-info' : 'text-bg-secondary'">
                  {{ item.role_display }}
                </span>
              </td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-primary" @click="onProfileEditClick(item)" data-bs-toggle="modal" data-bs-target="#editProfileModal">
                  <i class="bi bi-pencil"></i>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <template #modals>
      <EditModal id="editProfileModal" title="Редактировать профиль" @save="onUpdateProfile">
        <div class="mb-3">
          <label class="form-label">Логин</label>
          <input class="form-control" :value="profileToEdit.username" disabled />
        </div>
        <div class="mb-3">
          <label class="form-label">Фамилия</label>
          <input class="form-control" v-model="profileToEdit.last_name" />
        </div>
        <div class="mb-3">
          <label class="form-label">Имя</label>
          <input class="form-control" v-model="profileToEdit.first_name" />
        </div>
        <div class="mb-3">
          <label class="form-label">Отчество</label>
          <input class="form-control" v-model="profileToEdit.patronymic_name" />
        </div>
        <div class="mb-3">
          <label class="form-label">Роль</label>
          <select class="form-select" v-model="profileToEdit.role">
            <option v-for="r in ROLES" :key="r.value" :value="r.value">{{ r.label }}</option>
          </select>
        </div>
      </EditModal>
    </template>
  </CrudPage>
</template>
