export const API=import.meta.env.DEV?(import.meta.env.VITE_API_URL||'http://localhost:8000'):(import.meta.env.VITE_API_URL||'');
export const posterSrc=(url)=>url?.startsWith('/')?`${API}${url}`:url;
const getToken=()=>localStorage.getItem('hp_token');
export async function api(path, {anonymous=false, ...options}={}) {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const token = !anonymous && getToken();
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const response = await fetch(API + path, {...options, headers});
  if (response.ok) return response.json();

  const {detail} = await response.json().catch(() => ({}));
  let message = detail?.message;
  if (typeof detail === 'string') message = detail;
  if (Array.isArray(detail)) message = detail.map(item => item?.msg).filter(Boolean).join('; ');
  throw new Error(message || `Request failed (${response.status})`);
}

const pendingDetails = new Map();

export function getEventDetails(id) {
  const path = `/api/hackathons/${id}`;
  if (!pendingDetails.has(path)) {
    const request = api(path, {anonymous:true}).finally(() => pendingDetails.delete(path));
    pendingDetails.set(path, request);
  }
  return pendingDetails.get(path);
}
