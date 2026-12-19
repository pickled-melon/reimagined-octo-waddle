<script setup>
import { computed } from 'vue';
import { Bar } from 'vue-chartjs';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement } from 'chart.js';

ChartJS.register(CategoryScale, LinearScale, BarElement);

const props = defineProps({
  dailyLoad: { type: Object, default: () => ({}) }
});

const WEEK_LABELS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб'];

const values = computed(() =>
  WEEK_LABELS.map((_, i) => Number(props.dailyLoad?.[String(i + 1)] ?? 0) || 0)
);

const maxValue = computed(() => Math.max(1, ...values.value));

const ariaLabel = computed(() =>
  'Нагрузка по дням: ' + values.value.map((v, i) => `${WEEK_LABELS[i]} ${v}`).join(', ')
);

const data = computed(() => ({
  labels: WEEK_LABELS,
  datasets: [{
    data: values.value,
    backgroundColor: '#0d6efd',
    borderRadius: 2,
    minBarLength: 3,
    barPercentage: 0.8,
    categoryPercentage: 0.9
  }]
}));

const options = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  layout: { padding: 0 },
  plugins: {
    legend: { display: false }
  },
  scales: {
    x: {
      grid: { display: false },
      border: { display: false },
      ticks: { color: '#6c757d', font: { size: 9 }, padding: 0 }
    },
    y: { display: false, beginAtZero: true, max: maxValue.value }
  }
}));
</script>

<template>
  <div class="load-chart" role="img" :aria-label="ariaLabel">
    <Bar :data="data" :options="options" />
  </div>
</template>

<style scoped>
.load-chart {
  position: relative;
  width: 100%;
  height: 44px;
}
</style>
