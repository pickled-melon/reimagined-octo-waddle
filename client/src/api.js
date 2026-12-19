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
  return data?.detail
    || data?.non_field_errors?.[0]
    || fallback;
}
