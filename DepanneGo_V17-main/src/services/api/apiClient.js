import { storageService } from '../storage/storageService.js';

const RAW_API_BASE_URL =
  (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) || '';

const API_BASE_URL = RAW_API_BASE_URL.replace(/\/+$/, '').replace(/\/api\/v1$/, '');
const API_PREFIX = '/api/v1';

let refreshPromise = null;
let onAuthFailureHandler = null;

export const isApiConfigured = () => Boolean(API_BASE_URL);

export const setAuthFailureHandler = (handler) => {
  onAuthFailureHandler = typeof handler === 'function' ? handler : null;
};

function buildUrl(path) {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  if (normalizedPath.startsWith(`${API_PREFIX}/`) || normalizedPath === API_PREFIX) {
    return `${API_BASE_URL}${normalizedPath}`;
  }
  return `${API_BASE_URL}${API_PREFIX}${normalizedPath}`;
}

async function parseErrorResponse(response) {
  const payload = await response.json().catch(() => ({}));
  let message = payload.detail || payload.message;

  if (!message && payload && typeof payload === 'object') {
    const firstKey = Object.keys(payload)[0];
    const firstVal = firstKey ? payload[firstKey] : null;
    if (Array.isArray(firstVal) && firstVal.length > 0) {
      message = String(firstVal[0]);
    } else if (typeof firstVal === 'string') {
      message = firstVal;
    }
  }

  const error = new Error(message || `HTTP ${response.status}`);
  error.status = response.status;
  error.payload = payload;
  return error;
}

async function refreshAccessToken() {
  if (refreshPromise) {
    return refreshPromise;
  }

  const currentTokens = storageService.getAuthTokens();
  const refreshToken = currentTokens?.refresh;

  if (!refreshToken) {
    throw new Error('Session expirée. Veuillez vous reconnecter.');
  }

  refreshPromise = (async () => {
    const response = await fetch(buildUrl('/auth/token/refresh/'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: refreshToken })
    });

    if (!response.ok) {
      const error = await parseErrorResponse(response);
      throw error;
    }

    const data = await response.json();
    const updatedTokens = {
      access: data.access,
      refresh: data.refresh || refreshToken
    };
    storageService.setAuthTokens(updatedTokens);
    return updatedTokens;
  })();

  try {
    return await refreshPromise;
  } catch (error) {
    storageService.clearSession();
    if (onAuthFailureHandler) {
      onAuthFailureHandler(error);
    }
    throw error;
  } finally {
    refreshPromise = null;
  }
}

async function request(
  path,
  { method = 'GET', body, headers = {}, signal, skipAuth = false, _retry = false } = {}
) {
  if (!API_BASE_URL) {
    throw new Error('Backend API URL is not configured (VITE_API_BASE_URL).');
  }

  const tokens = storageService.getAuthTokens();
  const authHeader = !skipAuth && tokens?.access ? { Authorization: `Bearer ${tokens.access}` } : {};
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData;

  const response = await fetch(buildUrl(path), {
    method,
    headers: {
      ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
      ...authHeader,
      ...headers
    },
    body: body !== undefined ? (isFormData ? body : JSON.stringify(body)) : undefined,
    signal
  });

  if (response.status === 401 && !skipAuth && !_retry) {
    const latestTokens = storageService.getAuthTokens();
    if (latestTokens?.refresh) {
      await refreshAccessToken();
      return request(path, {
        method,
        body,
        headers,
        signal,
        skipAuth,
        _retry: true
      });
    }
    storageService.clearSession();
    if (onAuthFailureHandler) {
      onAuthFailureHandler();
    }
  }

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  if (response.status === 204) return null;
  return response.json();
}

export const apiClient = {
  get: (path, options) => request(path, { ...options, method: 'GET' }),
  post: (path, body, options) => request(path, { ...options, method: 'POST', body }),
  put: (path, body, options) => request(path, { ...options, method: 'PUT', body }),
  patch: (path, body, options) => request(path, { ...options, method: 'PATCH', body }),
  delete: (path, options) => request(path, { ...options, method: 'DELETE' }),
  isApiConfigured,
  setAuthFailureHandler
};
