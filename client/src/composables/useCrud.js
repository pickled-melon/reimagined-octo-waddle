import { ref, watch, provide, computed } from 'vue';
import axios from 'axios';
import { useRouter } from 'vue-router';
import useProfileStore from '@/stores/profileStore';
import { storeToRefs } from 'pinia';
import notyf from '@/notify';
import { getErrorDetail } from '@/api';

export const crudLoadingKey = Symbol('crudLoading');

export function useCrud(apiUrl) {
  const router = useRouter();
  const profileStore = useProfileStore();
  const { isSuperuser, userRole } = storeToRefs(profileStore);
  const canManage = computed(() =>
    isSuperuser.value || userRole.value === 1
  );

  const items = ref([]);
  const totalCount = ref(0);
  const currentPage = ref(1);
  const pageSize = 20;
  const loading = ref(false);
  const stats = ref(null);
  provide(crudLoadingKey, loading);

  const users = ref([]);
  const selectedUserId = ref('');
  const filters = ref({});

  async function fetchUsers() {
    if (canManage.value) {
      const r = await axios.get('/api/profile/all/');
      users.value = r.data;
    }
  }

  async function fetchStats() {
    let url = `${apiUrl}stats/`;
    if (canManage.value && selectedUserId.value) {
      url += `?user=${selectedUserId.value}`;
    }
    const r = await axios.get(url);
    stats.value = r.data;
  }

  async function fetchData(page = 1) {
    loading.value = true;
    try {
      let url = `${apiUrl}?page=${page}`;
      if (canManage.value && selectedUserId.value) {
        url += `&user=${selectedUserId.value}`;
      }
      for (const [key, value] of Object.entries(filters.value)) {
        if (value !== null && value !== undefined && value !== '') {
          url += '&' + key + '=' + value;
        }
      }
      const r = await axios.get(url);
      items.value = r.data.results;
      totalCount.value = r.data.count;
      if (currentPage.value !== page) currentPage.value = page;
      return items.value;
    } catch (error) {
      const detail = await getErrorDetail(error, 'Ошибка загрузки данных');
      if (detail !== 'Требуется подтверждение через 2FA') notyf.error(detail);
      return [];
    } finally {
      loading.value = false;
    }
  }

  async function createItem(payload, config) {
    await axios.post(apiUrl, payload, config);
    await fetchData(1);
    await fetchStats();
  }

  async function updateItem(id, payload, options = {}) {
    const { method = 'put', ...config } = options;
    await axios({ url: `${apiUrl}${id}/`, method, data: payload, ...config });
    await fetchData(currentPage.value);
    await fetchStats();
  }

  async function onRemove(id, confirmMessage) {
    if (!confirm(confirmMessage)) return false;
    if (!profileStore.checkOtpBeforeAction(router)) return false;
    try {
      await axios.delete(`${apiUrl}${id}/`);
    } catch (error) {
      const detail = await getErrorDetail(error, 'Ошибка удаления');
      if (detail !== 'Требуется подтверждение через 2FA') notyf.error(detail);
      return false;
    }
    const targetPage = items.value.length === 1 && currentPage.value > 1
      ? currentPage.value - 1
      : currentPage.value;
    await fetchData(targetPage);
    await fetchStats();
    return true;
  }

  watch(selectedUserId, () => {
    fetchData(1);
    fetchStats();
  });

  watch(currentPage, (newPage) => {
    fetchData(newPage);
  });

  watch(filters, () => {
    fetchData(1);
  }, { deep: true });

  return {
    items,
    totalCount,
    currentPage,
    pageSize,
    loading,
    stats,
    users,
    selectedUserId,
    filters,
    isSuperuser,
    fetchUsers,
    fetchData,
    fetchStats,
    createItem,
    updateItem,
    onRemove
  };
}
