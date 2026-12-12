import { apiClient } from '../../../services/api/apiClient.js';

function buildQuery(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '' && value !== 'ALL') {
      qs.set(key, String(value));
    }
  });
  const str = qs.toString();
  return str ? `?${str}` : '';
}

export const adminService = {
  async getDashboardStats() {
    return apiClient.get('/admin/dashboard/stats/');
  },

  async getDashboardActivity(params = {}) {
    return apiClient.get(`/admin/dashboard/activity/${buildQuery(params)}`);
  },

  async listUsers(params = {}) {
    return apiClient.get(`/admin/users/${buildQuery(params)}`);
  },

  async getUserDetail(userId) {
    return apiClient.get(`/admin/users/${userId}/`);
  },

  async updateUserStatus(userId, isActive, reason = '') {
    return apiClient.patch(`/admin/users/${userId}/status/`, {
      is_active: isActive,
      reason
    });
  },

  async listProfessionals(params = {}) {
    return apiClient.get(`/admin/professionals/${buildQuery(params)}`);
  },

  async listPendingProfessionals() {
    return apiClient.get('/admin/professionals/pending/');
  },

  async getProfessionalDetail(proId) {
    return apiClient.get(`/admin/professionals/${proId}/`);
  },

  async approveProfessional(proId, reason = '') {
    return apiClient.post(`/admin/professionals/${proId}/approve/`, { reason });
  },

  async rejectProfessional(proId, reason = '') {
    return apiClient.post(`/admin/professionals/${proId}/reject/`, { reason });
  },

  async suspendProfessional(proId, reason = '') {
    return apiClient.post(`/admin/professionals/${proId}/suspend/`, { reason });
  },

  async listRequests(params = {}) {
    return apiClient.get(`/admin/requests/${buildQuery(params)}`);
  },

  async getRequestDetail(requestId) {
    return apiClient.get(`/admin/requests/${requestId}/`);
  },

  async listReviews(params = {}) {
    return apiClient.get(`/admin/reviews/${buildQuery(params)}`);
  },

  async deleteReview(reviewId, reason) {
    return apiClient.delete(`/admin/reviews/${reviewId}/?reason=${encodeURIComponent(reason)}`, {
      body: { reason }
    });
  },

  async updateAdminProfile(payload) {
    return apiClient.patch('/auth/me/', payload);
  },

  async listServices() {
    const data = await apiClient.get('/services/');
    return Array.isArray(data) ? data : data?.results || [];
  },

  async createService(payload) {
    return apiClient.post('/services/', payload);
  },

  async updateService(serviceId, payload) {
    return apiClient.patch(`/services/${serviceId}/`, payload);
  },

  async deleteService(serviceId) {
    return apiClient.delete(`/services/${serviceId}/`);
  }
};
