const APP_STORAGE_KEY = 'depannego_final_v3';
const TOKEN_STORAGE_KEY = 'depannego_auth_tokens';

export const storageService = {
  loadAppState() {
    try {
      return JSON.parse(localStorage.getItem(APP_STORAGE_KEY) || '{}');
    } catch {
      return {};
    }
  },

  saveAppState(state) {
    try {
      localStorage.setItem(APP_STORAGE_KEY, JSON.stringify(state));
    } catch {
      // ignore storage quota errors
    }
  },

  clearAppState() {
    try {
      localStorage.removeItem(APP_STORAGE_KEY);
    } catch {
      // ignore
    }
  },

  getAuthTokens() {
    try {
      const raw = localStorage.getItem(TOKEN_STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },

  setAuthTokens(tokens) {
    try {
      if (!tokens) {
        localStorage.removeItem(TOKEN_STORAGE_KEY);
      } else {
        localStorage.setItem(TOKEN_STORAGE_KEY, JSON.stringify(tokens));
      }
    } catch {
      // ignore
    }
  },

  clearAuthTokens() {
    try {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    } catch {
      // ignore
    }
  },

  clearSession() {
    this.clearAuthTokens();
    this.clearAppState();
  }
};
