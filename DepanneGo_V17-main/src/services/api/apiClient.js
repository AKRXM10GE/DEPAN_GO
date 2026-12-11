import { storageService } from '../storage/storageService.js';

/**
 * Client HTTP centralisé préparé pour la future API Django REST Framework.
 * - Lit VITE_API_BASE_URL (si configuré)
 * - Injecte automatiquement le JWT Bearer token si présent
 * - Gère proprement les erreurs HTTP JSON
 */
const API_BASE_URL = (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) || '';

export const isApiConfigured = () => Boolean(API_BASE_URL);

async function request(path, { method = 'GET', body, headers = {}, signal } = {}) {
  if (!API_BASE_URL) {
    throw new Error('Backend API URL is not configured (VITE_API_BASE_URL). Using local mock mode.');
  }

  const tokens = storageService.getAuthTokens();
  const authHeader = tokens?.access ? { Authorization: `Bearer ${tokens.access}` } : {};

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...authHeader,
      ...headers
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    const error = new Error(errorPayload.detail || errorPayload.message || `HTTP ${response.status}`);
    error.status = response.status;
    error.payload = errorPayload;
    throw error;
  }

  if (response.status === 204) return null;
  return response.json();
}

export const apiClient = {
  get: (path, options) => request(path, { ...options, method: 'GET' }),
  post: (path, body, options) => request(path, { ...options, method: 'POST', body }),
  put: (path, body, options) => request(path, { ...options, method: 'PUT', body }),
  patch: (path, body, options) => request(path, { ...options, method: 'PATCH', body }),
  delete: (path, options) => request(path, { ...options, method: 'DELETE' })
};
