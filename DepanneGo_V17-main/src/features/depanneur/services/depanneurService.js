import { apiClient } from '../../../services/api/apiClient.js';
import { formatPriceDzd, STATUS_LABELS_FR, toFrontendProblemLabel } from '../../driver/services/driverService.js';

export const APPROVAL_LABELS_FR = {
  PENDING: 'En attente de validation',
  APPROVED: 'Approuvé',
  REJECTED: 'Rejeté',
  SUSPENDED: 'Suspendu'
};

export function normalizeDepanneurRequest(raw) {
  if (!raw) return null;
  const lat = raw.pickup_latitude != null ? Number(raw.pickup_latitude) : null;
  const lng = raw.pickup_longitude != null ? Number(raw.pickup_longitude) : null;
  const hasCoords = lat !== null && lng !== null && !Number.isNaN(lat) && !Number.isNaN(lng);

  return {
    id: raw.id,
    referenceCode: raw.reference_code,
    clientName: `Conducteur · ${raw.reference_code}`,
    avatar: null,
    initials: 'DG',
    vehicle: raw.vehicle_label || 'Véhicule non précisé',
    issue: `${toFrontendProblemLabel(raw.problem_type)}${
      raw.issue_description ? ` — ${raw.issue_description}` : ''
    }`,
    location: raw.pickup_address || 'Position GPS transmise',
    coords: hasCoords ? [lat, lng] : null,
    price: formatPriceDzd(raw.price_dzd),
    status: raw.status,
    statusLabel: STATUS_LABELS_FR[raw.status] || raw.status,
    time: raw.created_at
      ? new Date(raw.created_at).toLocaleString('fr-FR', {
          day: '2-digit',
          month: 'short',
          hour: '2-digit',
          minute: '2-digit'
        })
      : '',
    raw
  };
}

export const depanneurService = {
  async getMyProfile() {
    return apiClient.get('/depanneurs/me/');
  },

  async updateMyProfile(payload) {
    return apiClient.patch('/depanneurs/me/', payload);
  },

  async updateAvailability(isOnline) {
    return apiClient.patch('/depanneurs/me/', { is_online: isOnline });
  },

  async listRequests() {
    const data = await apiClient.get('/depanneur/requests/');
    const items = Array.isArray(data) ? data : data?.results || [];
    return items.map(normalizeDepanneurRequest);
  },

  async updateRequestStatus(requestId, status, note = '') {
    const data = await apiClient.patch(`/depanneur/requests/${requestId}/status/`, {
      status,
      note
    });
    return normalizeDepanneurRequest(data);
  },

  async respondToRequest(requestId, status, note = '') {
    return this.updateRequestStatus(requestId, status, note);
  },

  async listHistory() {
    const data = await apiClient.get('/depanneur/history/');
    const items = Array.isArray(data) ? data : data?.results || [];
    return items.map(normalizeDepanneurRequest);
  },

  async sendGpsLocation(requestId, latitude, longitude) {
    return apiClient.post(`/tracking/${requestId}/location/`, {
      latitude: Number(latitude).toFixed(6),
      longitude: Number(longitude).toFixed(6)
    });
  },

  async getProviderReviews(providerId) {
    if (!providerId) return [];
    const data = await apiClient.get(`/reviews/providers/${providerId}/`);
    return Array.isArray(data) ? data : data?.results || [];
  },

  async getProviderServices(providerId) {
    if (!providerId) return [];
    const data = await apiClient.get(`/providers/${providerId}/services/`);
    return Array.isArray(data) ? data : data?.results || [];
  }
};
