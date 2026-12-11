import { ROLES } from '../../../constants/roles.js';
import { apiClient, isApiConfigured } from '../../../services/api/apiClient.js';
import { storageService } from '../../../services/storage/storageService.js';

/**
 * Service d'authentification.
 * Utilise le mode mock local tant que VITE_API_BASE_URL n'est pas configuré,
 * puis basculera vers les endpoints JWT Django REST Framework.
 */
export const authService = {
  async login({ email, password, selectedRole }) {
    if (isApiConfigured()) {
      const data = await apiClient.post('/auth/login/', { email, password, role: selectedRole });
      if (data?.tokens) {
        storageService.setAuthTokens(data.tokens);
      }
      return data;
    }

    const detectedRole = email.toLowerCase().includes('admin') ? ROLES.ADMIN : selectedRole;
    let formattedName = '';
    if (email.trim()) {
      const rawPrefix = email.trim().split('@')[0].replace(/[._-]+/g, ' ');
      formattedName = rawPrefix
        .split(' ')
        .filter(Boolean)
        .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
        .join(' ');
    }

    return {
      role: detectedRole,
      name: formattedName,
      email: email.trim()
    };
  },

  async signup({ name, email, password, phone, commune, selectedRole }) {
    if (isApiConfigured()) {
      const data = await apiClient.post('/auth/register/', {
        name,
        email,
        password,
        phone,
        commune,
        role: selectedRole
      });
      if (data?.tokens) {
        storageService.setAuthTokens(data.tokens);
      }
      return data;
    }

    return {
      role: selectedRole,
      name: name.trim(),
      email: email.trim(),
      phone: phone.trim(),
      commune
    };
  },

  logout() {
    storageService.clearAuthTokens();
  }
};
