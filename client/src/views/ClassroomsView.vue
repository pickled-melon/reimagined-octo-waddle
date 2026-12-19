<script setup>
import { ref, onBeforeMount } from 'vue';
import axios from 'axios';
import { useCrud } from '@/composables/useCrud';
import CrudPage from '@/components/CrudPage.vue';
import ClassroomCard from '@/components/ClassroomCard.vue';
import notyf from '@/notify';

const {
  items, totalCount, currentPage, pageSize, stats,
  users, selectedUserId, fetchUsers, fetchData, fetchStats, onRemove
} = useCrud('/api/classrooms/');

const classroomStatsConfig = [
  { key: 'count', label: 'Всего' },
  { key: 'avg', label: 'Ср. вместимость', format: 'float' },
  { key: 'max', label: 'Макс. вместимость' },
  { key: 'min', label: 'Мин. вместимость' },
];

const classroomToEdit = ref({});
const classroomToAdd = ref({});
const saving = ref(false);

const classroomPictureRef = ref();
const classroomAddImageUrl = ref();
const classroomEditPictureRef = ref();
const classroomEditImageUrl = ref();
const classroomModalPictureUrl = ref('');

function classroomAddPictureChange() {
  classroomAddImageUrl.value = URL.createObjectURL(classroomPictureRef.value.files[0]);
}

function classroomEditPictureChange() {
  if (classroomEditPictureRef.value.files.length === 0) {
    classroomEditImageUrl.value = '';
    return;
  }
  classroomEditImageUrl.value = URL.createObjectURL(classroomEditPictureRef.value.files[0]);
}

async function onClassroomAdd() {
  saving.value = true;
  try {
    const formData = new FormData();
    if (classroomPictureRef.value && classroomPictureRef.value.files.length > 0) {
      formData.append('picture', classroomPictureRef.value.files[0]);
    }
    formData.set('number', classroomToAdd.value.number);
    formData.set('capacity', classroomToAdd.value.capacity);

    await axios.post("/api/classrooms/", formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });

    classroomToAdd.value = {};
    classroomAddImageUrl.value = '';
    if (classroomPictureRef.value) classroomPictureRef.value.value = '';
    await fetchData(1);
    await fetchStats();
  } finally {
    saving.value = false;
  }
}

function onClassroomEditClick(classroom) {
  classroomToEdit.value = { ...classroom };
  classroomEditImageUrl.value = '';
  classroomEditPictureRef.value.value = '';
}

async function onUpdateClassroom() {
  saving.value = true;
  try {
    const formData = new FormData();
    formData.set('number', classroomToEdit.value.number);
    formData.set('capacity', classroomToEdit.value.capacity);

    if (classroomEditPictureRef.value && classroomEditPictureRef.value.files.length > 0) {
      formData.append('picture', classroomEditPictureRef.value.files[0]);
    }

    await axios.put(`/api/classrooms/${classroomToEdit.value.id}/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });

    await fetchData(currentPage.value);
    await fetchStats();
  } finally {
    saving.value = false;
  }
}

async function onDeleteClassroom(item) {
  await onRemove(item.id, `Удалить кабинет ${item.number}?`);
  await fetchStats();
}

function onShowPicture(url) {
  classroomModalPictureUrl.value = url;
}

onBeforeMount(async () => {
  await fetchUsers();
  await fetchData(1);
  await fetchStats();
});
</script>

<template>
  <CrudPage
    title="Кабинеты"
    icon="bi-door-open"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="classroomStatsConfig"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #form>
      <div class="card shadow-sm mb-3 border-0">
        <div class="card-header bg-white border-bottom-0 pt-3">
          <i class="bi bi-plus-circle me-2 text-primary"></i>Добавить кабинет
        </div>
        <div class="card-body">
          <form @submit.prevent.stop="onClassroomAdd">
            <div class="row g-3 align-items-end">
              <div class="col-md-4">
                <label class="form-label">Номер</label>
                <input type="text" class="form-control" v-model="classroomToAdd.number" required />
              </div>
              <div class="col-md-4">
                <label class="form-label">Вместимость</label>
                <input type="number" class="form-control" v-model="classroomToAdd.capacity" min="1" required />
              </div>
              <div class="col-md-2">
                <label class="form-label">Картинка</label>
                <input class="form-control" type="file" ref="classroomPictureRef" @change="classroomAddPictureChange" />
              </div>
              <div class="col-md-2">
                <button class="btn btn-primary w-100" :disabled="saving"><i class="bi bi-plus-lg me-1"></i>Добавить</button>
              </div>
              <div v-if="classroomAddImageUrl" class="col-md-2">
                <img :src="classroomAddImageUrl" class="rounded shadow-sm" style="max-height: 60px;" alt="">
              </div>
            </div>
          </form>
        </div>
      </div>
    </template>

    <template #content>
      <div v-if="items.length === 0" class="alert alert-info shadow-sm border-0">
        Кабинетов не найдено.
      </div>
      <div v-else class="row g-3 pb-3">
        <div v-for="item in items" :key="item.id" class="col-sm-6 col-md-4 col-xl-3">
          <ClassroomCard
            :item="item"
            @edit="onClassroomEditClick"
            @remove="onDeleteClassroom"
            @show-picture="onShowPicture"
          />
        </div>
      </div>
    </template>

    <template #modals>
      <div class="modal fade" id="editClassroomModal" tabindex="-1">
        <div class="modal-dialog modal-dialog-centered">
          <div class="modal-content border-0 shadow">
            <div class="modal-header bg-light">
              <h5 class="modal-title">Редактировать кабинет</h5>
              <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
              <div class="row g-3">
                <div class="col-12">
                  <label class="form-label">Номер</label>
                  <input type="text" class="form-control" v-model="classroomToEdit.number" required />
                </div>
                <div class="col-12">
                  <label class="form-label">Вместимость</label>
                  <input type="number" class="form-control" v-model="classroomToEdit.capacity" min="1" required />
                </div>
                <div class="col-12">
                  <label class="form-label">Картинка</label>
                  <input class="form-control" type="file" ref="classroomEditPictureRef" @change="classroomEditPictureChange" />
                </div>
                <div v-if="classroomEditImageUrl" class="col-12">
                  <img :src="classroomEditImageUrl" class="rounded shadow-sm" style="max-height: 60px;" alt="">
                </div>
              </div>
            </div>
            <div class="modal-footer bg-light">
              <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Отмена</button>
              <button type="button" class="btn btn-primary" :disabled="saving" data-bs-dismiss="modal" @click="onUpdateClassroom">Сохранить</button>
            </div>
          </div>
        </div>
      </div>

      <div class="modal fade" id="classroomPictureModal" tabindex="-1">
        <div class="modal-dialog modal-dialog-centered modal-lg">
          <div class="modal-content border-0 shadow-lg">
            <div class="modal-header border-0">
              <h5 class="modal-title">Просмотр</h5>
              <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body text-center pb-4">
              <img :src="classroomModalPictureUrl" class="img-fluid rounded" style="max-height: 75vh;" alt="">
            </div>
          </div>
        </div>
      </div>
    </template>
  </CrudPage>
</template>
