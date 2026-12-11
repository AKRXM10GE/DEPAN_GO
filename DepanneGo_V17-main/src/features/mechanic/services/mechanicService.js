import { apiClient, isApiConfigured } from '../../../services/api/apiClient.js';

/**
 * Service Mécanicien.
 * Préparé pour les futurs endpoints Django REST Framework.
 */
export const mechanicService = {
  async updateAvailability(isOnline) {
    if (isApiConfigured()) {
      return apiClient.patch('/mechanic/availability/', { is_online: isOnline });
    }
    return { isOnline };
  },

  async respondToRequest(requestId, status) {
    if (isApiConfigured()) {
      return apiClient.patch(`/mechanic/requests/${requestId}/`, { status });
    }
    return { id: requestId, status };
  }
};
