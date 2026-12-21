<script setup>
import { computed } from 'vue';
import { Bar } from 'vue-chartjs';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement } from 'chart.js';

ChartJS.register(CategoryScale, LinearScale, BarElement);

const props = defineProps({
  dailyLoad: { type: Object, default: () => ({}) }
});

const WEEK_LABELS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб'];

const chart = computed(() => {
  const values = WEEK_LABELS.map((_, i) => Number(props.dailyLoad?.[i + 1] ?? 0) || 0);

  return {
    ariaLabel: 'Нагрузка по дням: ' + values.map((v, i) => `${WEEK_LABELS[i]} ${v}`).join(', '),
    data: {
      labels: WEEK_LABELS,
      datasets: [{
        data: values,
        backgroundColor: '#0d6efd',
        minBarLength: 3
      }]
    }
  };
});

const options = {
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  plugins: {
    legend: { display: false }
  },
  scales: {
    x: {
      grid: { display: false },
      border: { display: false },
      ticks: { color: '#6c757d', font: { size: 9 } }
    },
    y: { display: false, beginAtZero: true }
  }
};
</script>

<template>
  <div class="load-chart" role="img" :aria-label="chart.ariaLabel">
    <Bar :data="chart.data" :options="options" />
  </div>
</template>

<style scoped>
.load-chart {
  position: relative;
  width: 100%;
  height: 44px;
}
</style>