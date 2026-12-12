import { apiClient } from '../../../services/api/apiClient.js';

export const notificationService = {
  async listNotifications(page = 1) {
    return apiClient.get(`/notifications/?page=${page}`);
  },

  async getUnreadCount() {
    return apiClient.get('/notifications/unread-count/');
  },

  async markAsRead(notificationId) {
    return apiClient.post(`/notifications/${notificationId}/read/`, {});
  },

  async markAllAsRead() {
    return apiClient.post('/notifications/read-all/', {});
  },

  async deleteNotification(notificationId) {
    return apiClient.delete(`/notifications/${notificationId}/`);
  }
};
