<script setup>
import { ref, onBeforeMount } from 'vue';
import { useCrud } from '@/composables/useCrud';
import { getAll } from '@/api';
import CrudPage from '@/components/CrudPage.vue';
import FormCard from '@/components/FormCard.vue';
import EditModal from '@/components/EditModal.vue';
import SubjectAlbumModal from '@/components/SubjectAlbumModal.vue';
import ImagePreviewModal from '@/components/ImagePreviewModal.vue';

const {
  items, totalCount, currentPage, pageSize, stats,
  users, selectedUserId, fetchUsers, fetchData, fetchStats,
  createItem, updateItem, onRemove
} = useCrud('/api/subjects/');

const subjectStatsConfig = [
  { key: 'count', label: 'Всего' },
  { key: 'extracurricular_percent', label: 'Внеурочных', suffix: '%', format: 'float' },
  { key: 'avg_difficulty', label: 'Ср. трудность', format: 'float' },
  { key: 'total_hours', label: 'Всего часов' },
];

const classrooms = ref([]);
const groups = ref([]);
const formLoading = ref(true);
const subjectToAdd = ref({ classrooms: [], groups: [] });
const subjectToEdit = ref({ classrooms: [], groups: [] });

const albumSubject = ref({});
const albumPictures = ref([]);
const viewPictureUrl = ref('');

const SUBJECT_TYPES = [
  { value: 'classroom', label: 'Классно-урочный' },
  { value: 'extracurricular', label: 'Внеурочный' },
];

function difficultyBadgeClass(score) {
  if (!score) return 'text-bg-light border text-dark';
  if (score >= 8) return 'text-bg-danger';
  if (score >= 5) return 'text-bg-warning';
  return 'text-bg-success';
}

function groupName(id) {
  const group = groups.value.find(g => g.id === id);
  return group ? group.name : id;
}

function buildSubjectForm(subject, defaultType) {
  const formData = new FormData();
  formData.set('title', subject.title);
  formData.set('type', subject.type || defaultType);
  for (const id of subject.classrooms || []) {
    formData.append('classrooms', id);
  }
  for (const id of subject.groups || []) {
    formData.append('groups', id);
  }
  return formData;
}

async function onSubjectAdd() {
  await createItem(buildSubjectForm(subjectToAdd.value, 'classroom'), {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  subjectToAdd.value = { classrooms: [], groups: [] };
}

function onSubjectEditClick(subject) {
  subjectToEdit.value = {
    ...subject,
    classrooms: [...(subject.classrooms || [])],
    groups: [...(subject.groups || [])]
  };
}

async function onUpdateSubject() {
  await updateItem(
    subjectToEdit.value.id,
    buildSubjectForm(subjectToEdit.value),
    { headers: { 'Content-Type': 'multipart/form-data' } }
  );
}

async function onDeleteSubject(item) {
  await onRemove(item.id, `Удалить дисциплину "${item.title}"?`);
}

function onAlbumEditClick(subject) {
  albumSubject.value = { ...subject };
  albumPictures.value = subject.pictures ? [...subject.pictures] : [];
}

async function refreshAlbum() {
  await fetchData(currentPage.value);
  const updated = items.value.find(s => s.id === albumSubject.value.id);
  albumPictures.value = updated && updated.pictures ? [...updated.pictures] : [];
}

function onShowPicture(url) {
  viewPictureUrl.value = url;
}

onBeforeMount(async () => {
  await fetchUsers();
  await Promise.all([
    getAll('/api/classrooms/').then(data => { classrooms.value = data; }),
    getAll('/api/study-groups/').then(data => { groups.value = data; }),
  ]).finally(() => {
    formLoading.value = false;
  });
  await fetchData(1);
  await fetchStats();
});
</script>

<template>
  <CrudPage
    title="Дисциплины"
    icon="bi-book"
    :total-count="totalCount"
    :current-page="currentPage"
    :page-size="pageSize"
    :users="users"
    :selected-user-id="selectedUserId"
    :stats="stats"
    :stats-config="subjectStatsConfig"
    @update:selected-user-id="selectedUserId = $event"
    @update:current-page="currentPage = $event"
  >
    <template #form>
      <FormCard title="Добавить дисциплину" @submit="onSubjectAdd">
        <div class="row g-3 align-items-end">
          <div class="col-md-3">
            <label class="form-label">Название</label>
            <input class="form-control" v-model="subjectToAdd.title" required />
          </div>
          <div class="col-md-2">
            <label class="form-label">Тип</label>
            <select class="form-select" v-model="subjectToAdd.type">
              <option v-for="t in SUBJECT_TYPES" :key="t.value" :value="t.value">{{ t.label }}</option>
            </select>
          </div>
          <div class="col-md-2">
            <label class="form-label">Требуемые кабинеты</label>
            <select class="form-select" multiple v-model="subjectToAdd.classrooms" :disabled="classrooms.length === 0">
              <option disabled v-if="classrooms.length === 0">Загрузка...</option>
              <option v-for="c in classrooms" :key="c.id" :value="c.id">{{ c.number }}</option>
            </select>
          </div>
          <div class="col-md-3">
            <label class="form-label">Учебные группы</label>
            <select class="form-select" multiple v-model="subjectToAdd.groups" :disabled="groups.length === 0">
              <option disabled v-if="groups.length === 0">Загрузка...</option>
              <option v-for="g in groups" :key="g.id" :value="g.id">{{ g.name }}</option>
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
              <th>Название</th>
              <th>Тип</th>
              <th>Часы/нед.</th>
              <th>Трудность</th>
              <th>Кабинеты</th>
              <th>Группы</th>
              <th>Альбом</th>
              <th>Автор</th>
              <th class="text-end">Действия</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td class="fw-semibold">{{ item.title }}</td>
              <td>
                <span class="badge rounded-pill" :class="item.type === 'classroom' ? 'text-bg-info' : 'text-bg-warning'">
                  {{ item.type_display }}
                </span>
              </td>
              <td>
                <span class="badge text-bg-light border" title="Суммарная нагрузка по всем классам">
                  <i class="bi bi-clock me-1"></i>{{ item.total_hours }} ч.
                </span>
              </td>
              <td>
                <span class="badge rounded-pill" :class="difficultyBadgeClass(item.avg_difficulty)" title="Средний балл трудности">
                  {{ item.avg_difficulty ? item.avg_difficulty.toFixed(1) : '—' }}
                </span>
              </td>
              <td>
                <span class="badge text-bg-secondary" title="Требуемые кабинеты">
                  <i class="bi bi-door-closed me-1"></i>{{ item.classrooms_count }}
                </span>
              </td>
              <td>
                <span v-for="gid in item.groups" :key="gid" class="badge text-bg-secondary me-1">{{ groupName(gid) }}</span>
                <span v-if="!item.groups || !item.groups.length" class="text-muted small fst-italic">—</span>
              </td>
              <td>
                <div v-if="item.pictures && item.pictures.length" class="d-flex gap-1 flex-wrap">
                  <img v-for="pic in item.pictures" :key="pic.id" :src="pic.image" class="rounded shadow-sm" style="max-height: 40px; cursor: pointer;" alt="" data-bs-toggle="modal" data-bs-target="#viewPictureModal" @click="onShowPicture(pic.image)">
                </div>
                <span v-else class="text-muted small fst-italic">Нет фото</span>
              </td>
              <td class="text-muted"><i class="bi bi-person-circle me-1"></i>{{ item.user_display }}</td>
              <td class="text-end">
                <button class="btn btn-sm btn-outline-secondary me-1" @click="onAlbumEditClick(item)" data-bs-toggle="modal" data-bs-target="#albumModal" title="Альбом">
                  <i class="bi bi-images"></i>
                </button>
                <button class="btn btn-sm btn-outline-primary me-1" @click="onSubjectEditClick(item)" data-bs-toggle="modal" data-bs-target="#editSubjectModal">
                  <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" @click="onDeleteSubject(item)">
                  <i class="bi bi-trash"></i>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <template #modals>
      <EditModal id="editSubjectModal" title="Редактировать дисциплину" :loading="formLoading" @save="onUpdateSubject">
        <div class="mb-3">
          <label class="form-label">Название</label>
          <input class="form-control" v-model="subjectToEdit.title" />
        </div>
        <div class="mb-3">
          <label class="form-label">Тип</label>
          <select class="form-select" v-model="subjectToEdit.type">
            <option v-for="t in SUBJECT_TYPES" :key="t.value" :value="t.value">{{ t.label }}</option>
          </select>
        </div>
        <div class="mb-3">
          <label class="form-label">Требуемые кабинеты</label>
          <select class="form-select" multiple v-model="subjectToEdit.classrooms">
            <option v-for="c in classrooms" :key="c.id" :value="c.id">{{ c.number }}</option>
          </select>
        </div>
        <div class="mb-3">
          <label class="form-label">Учебные группы</label>
          <select class="form-select" multiple v-model="subjectToEdit.groups">
            <option v-for="g in groups" :key="g.id" :value="g.id">{{ g.name }}</option>
          </select>
        </div>
      </EditModal>

      <SubjectAlbumModal
        :subject="albumSubject"
        :pictures="albumPictures"
        @refresh="refreshAlbum"
        @show-picture="onShowPicture"
      />

      <ImagePreviewModal id="viewPictureModal" :url="viewPictureUrl" />
    </template>
  </CrudPage>
</template>
