<script setup>
import { onBeforeMount } from 'vue';
import { useCrud } from '@/composables/useCrud';
import CrudPage from '@/components/CrudPage.vue';

const {
  items, totalCount, currentPage, pageSize, stats,
  users, selectedUserId, fetchUsers, fetchData, fetchStats
} = useCrud('/api/profile/');

const profileStatsConfig = [
  { key: 'count', label: 'Всего' },
];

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
    <template #content>
      <div class="card shadow-sm border-0 overflow-hidden">
        <table class="table table-hover align-middle mb-0 bg-white">
          <thead class="table-light sticky-top">
            <tr>
              <th>Логин</th>
              <th>ФИО</th>
              <th>Роль</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="items.length === 0">
              <td colspan="3" class="text-center text-muted py-4">Профилей пока нет</td>
            </tr>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.username }}</td>
              <td>{{ item.user_display }}</td>
              <td>{{ item.role_display }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </CrudPage>
</template>
