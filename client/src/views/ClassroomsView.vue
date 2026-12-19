<script setup>
import { ref, onBeforeMount } from 'vue';
import { useCrud } from '@/composables/useCrud';
import CrudPage from '@/components/CrudPage.vue';
import FormCard from '@/components/FormCard.vue';
import EditModal from '@/components/EditModal.vue';
import ImagePreviewModal from '@/components/ImagePreviewModal.vue';
import ClassroomCard from '@/components/ClassroomCard.vue';

const {
  items, totalCount, currentPage, pageSize, stats,
  users, selectedUserId, fetchUsers, fetchData, fetchStats,
  createItem, updateItem, onRemove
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

function buildClassroomForm(source, pictureRef) {
  const formData = new FormData();
  formData.set('number', source.number);
  formData.set('capacity', source.capacity);
  if (pictureRef.value && pictureRef.value.files.length > 0) {
    formData.append('picture', pictureRef.value.files[0]);
  }
  return formData;
}

async function onClassroomAdd() {
  saving.value = true;
  try {
    await createItem(buildClassroomForm(classroomToAdd.value, classroomPictureRef), {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    classroomToAdd.value = {};
    classroomAddImageUrl.value = '';
    if (classroomPictureRef.value) classroomPictureRef.value.value = '';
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
    await updateItem(
      classroomToEdit.value.id,
      buildClassroomForm(classroomToEdit.value, classroomEditPictureRef),
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
  } finally {
    saving.value = false;
  }
}

async function onDeleteClassroom(item) {
  await onRemove(item.id, `Удалить кабинет ${item.number}?`);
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
      <FormCard title="Добавить кабинет" @submit="onClassroomAdd">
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
      </FormCard>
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
      <EditModal id="editClassroomModal" title="Редактировать кабинет" :disabled="saving" @save="onUpdateClassroom">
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
      </EditModal>

      <ImagePreviewModal id="classroomPictureModal" :url="classroomModalPictureUrl" />
    </template>
  </CrudPage>
</template>
