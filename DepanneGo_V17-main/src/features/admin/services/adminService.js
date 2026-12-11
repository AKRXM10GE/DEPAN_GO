import { apiClient, isApiConfigured } from '../../../services/api/apiClient.js';

/**
 * Service Administrateur.
 * Préparé pour les futurs endpoints Django REST Framework.
 */
export const adminService = {
  async exportWeeklyReport() {
    if (isApiConfigured()) {
      return apiClient.post('/admin/reports/weekly/export/');
    }
    return { exported: true };
  },

  async resetEmployeePassword(email) {
    if (isApiConfigured()) {
      return apiClient.post('/admin/employees/reset-password/', { email });
    }
    return { sent: true };
  }
};
