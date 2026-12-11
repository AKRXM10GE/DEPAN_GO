import { ROLES, toBackendRole, toFrontendRole } from '../../../constants/roles.js';
import { apiClient } from '../../../services/api/apiClient.js';
import { storageService } from '../../../services/storage/storageService.js';

export const authService = {
  async login({ email, password }) {
    const data = await apiClient.post(
      '/auth/login/',
      {
        email: email.trim().toLowerCase(),
        password
      },
      { skipAuth: true }
    );

    const tokens = {
      access: data.access,
      refresh: data.refresh
    };
    storageService.setAuthTokens(tokens);

    return {
      tokens,
      user: data.user,
      role: toFrontendRole(data.user?.role)
    };
  },

  async signup({ name, email, password, passwordConfirm, phone, selectedRole }) {
    if (selectedRole === ROLES.ADMIN) {
      throw new Error("L'inscription publique en tant qu'administrateur n'est pas autorisée.");
    }

    const data = await apiClient.post(
      '/auth/register/',
      {
        email: email.trim().toLowerCase(),
        password,
        password_confirm: passwordConfirm,
        full_name: name.trim(),
        phone: (phone || '').trim(),
        role: toBackendRole(selectedRole)
      },
      { skipAuth: true }
    );

    const tokens = {
      access: data.access,
      refresh: data.refresh
    };
    storageService.setAuthTokens(tokens);

    return {
      tokens,
      user: data.user,
      role: toFrontendRole(data.user?.role)
    };
  },

  async getMe() {
    const user = await apiClient.get('/auth/me/');
    return {
      user,
      role: toFrontendRole(user?.role)
    };
  },

  async logout() {
    const tokens = storageService.getAuthTokens();
    try {
      if (tokens?.refresh) {
        await apiClient.post('/auth/logout/', { refresh: tokens.refresh });
      }
    } catch {
      // Always clear local session even if token was already expired/blacklisted
    } finally {
      storageService.clearSession();
    }
  }
};
