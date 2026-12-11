import { apiClient, isApiConfigured } from '../../../services/api/apiClient.js';

/**
 * Service Dépanneur.
 * Préparé pour les futurs endpoints Django REST Framework.
 */
export const depanneurService = {
  async updateAvailability(isOnline) {
    if (isApiConfigured()) {
      return apiClient.patch('/depanneur/availability/', { is_online: isOnline });
    }
    return { isOnline };
  },

  async respondToRequest(requestId, status) {
    if (isApiConfigured()) {
      return apiClient.patch(`/depanneur/requests/${requestId}/`, { status });
    }
    return { id: requestId, status };
  }
};
