import axios from 'axios';

export async function getAll(url) {
  const response = await axios.get(url, { params: { page_size: 1000 } });
  return response.data.results;
}

export async function getErrorDetail(error, fallback) {
  let data = error.response?.data;
  if (data instanceof Blob) {
    try {
      data = JSON.parse(await data.text());
    } catch {
      data = {};
    }
  }
  if (typeof data === 'string') {
    return data || fallback;
  }
  const detail = data?.detail
    || data?.error
    || data?.non_field_errors?.[0];
  if (detail) return detail;
  if (data && typeof data === 'object') {
    for (const value of Object.values(data)) {
      if (Array.isArray(value) && value.length) return String(value[0]);
      if (typeof value === 'string' && value) return value;
    }
  }
  return fallback;
}
