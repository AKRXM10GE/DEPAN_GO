import { apiClient, isApiConfigured } from '../../../services/api/apiClient.js';

/**
 * Service Conducteur (Driver).
 * Préparé pour les futurs endpoints Django REST Framework.
 */
export const driverService = {
  async createAssistanceRequest(payload) {
    if (isApiConfigured()) {
      return apiClient.post('/driver/requests/', payload);
    }
    return {
      id: `DG-0${Math.floor(143 + Math.random() * 800)}`,
      ...payload
    };
  },

  async submitRating(requestId, payload) {
    if (isApiConfigured()) {
      return apiClient.post(`/driver/requests/${requestId}/rating/`, payload);
    }
    return { ok: true };
  }
};
