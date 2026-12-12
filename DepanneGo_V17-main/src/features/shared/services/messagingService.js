import { apiClient } from '../../../services/api/apiClient.js';

export const messagingService = {
  async listConversations() {
    const data = await apiClient.get('/messaging/conversations/');
    return Array.isArray(data) ? data : data?.results || [];
  },

  async getConversation(conversationId) {
    return apiClient.get(`/messaging/conversations/${conversationId}/`);
  },

  async listMessages(conversationId, page = 1) {
    return apiClient.get(`/messaging/conversations/${conversationId}/messages/?page=${page}`);
  },

  async sendMessage(conversationId, content) {
    return apiClient.post(`/messaging/conversations/${conversationId}/messages/`, {
      content
    });
  },

  async markConversationRead(conversationId) {
    return apiClient.post(`/messaging/conversations/${conversationId}/read/`, {});
  },

  async getUnreadCount() {
    return apiClient.get('/messaging/unread-count/');
  }
};
