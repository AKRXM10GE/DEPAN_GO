import { apiClient } from '../../../services/api/apiClient.js';

export const MECHANIC_APPROVAL_LABELS_FR = {
  PENDING: 'En attente de validation',
  APPROVED: 'Approuvé',
  REJECTED: 'Rejeté',
  SUSPENDED: 'Suspendu'
};

export const MECHANIC_STATUS_LABELS_FR = {
  PENDING: 'En attente',
  ACCEPTED: 'Acceptée',
  REFUSED: 'Refusée',
  EN_ROUTE: 'En route',
  VEHICLE_PICKED_UP: 'Véhicule pris en charge',
  AT_GARAGE: 'Arrivé au garage',
  REPAIRING: 'Réparation en cours',
  COMPLETED: 'Terminée',
  CANCELLED: 'Annulée'
};

const PROBLEM_LABELS_FR = {
  BATTERY: 'Batterie',
  ENGINE: 'Moteur',
  TIRE: 'Pneu',
  FUEL: 'Carburant',
  OTHER: 'Autre'
};

export const MECHANIC_NEXT_STEPS = {
  ACCEPTED: [
    { status: 'EN_ROUTE', label: 'EN ROUTE' },
    { status: 'AT_GARAGE', label: 'AU GARAGE' },
    { status: 'REPAIRING', label: 'RÉPARATION' },
    { status: 'COMPLETED', label: 'TERMINER' }
  ],
  EN_ROUTE: [
    { status: 'VEHICLE_PICKED_UP', label: 'PRISE EN CHARGE' },
    { status: 'AT_GARAGE', label: 'AU GARAGE' },
    { status: 'REPAIRING', label: 'RÉPARATION' },
    { status: 'COMPLETED', label: 'TERMINER' }
  ],
  VEHICLE_PICKED_UP: [
    { status: 'AT_GARAGE', label: 'AU GARAGE' },
    { status: 'REPAIRING', label: 'RÉPARATION' },
    { status: 'COMPLETED', label: 'TERMINER' }
  ],
  AT_GARAGE: [
    { status: 'REPAIRING', label: 'RÉPARATION' },
    { status: 'COMPLETED', label: 'TERMINER' }
  ],
  REPAIRING: [{ status: 'COMPLETED', label: 'TERMINER' }]
};

function formatPriceDzd(value) {
  if (value == null || value === '') return 'Sur devis';
  const num = Number(value);
  if (Number.isNaN(num)) return String(value);
  return `${Math.round(num).toLocaleString('fr-FR')} DA`;
}

export function normalizeMechanicRequest(raw) {
  if (!raw) return null;
  const lat = raw.pickup_latitude != null ? Number(raw.pickup_latitude) : null;
  const lng = raw.pickup_longitude != null ? Number(raw.pickup_longitude) : null;
  const hasCoords = lat !== null && lng !== null && !Number.isNaN(lat) && !Number.isNaN(lng);
  const problemLabel = PROBLEM_LABELS_FR[raw.problem_type] || raw.problem_type || 'Autre';

  return {
    id: raw.id,
    referenceCode: raw.reference_code,
    clientName: `Conducteur · ${raw.reference_code}`,
    avatar: null,
    initials: 'DG',
    vehicle: raw.vehicle_label || 'Véhicule non précisé',
    issue: `${problemLabel}${raw.issue_description ? ` — ${raw.issue_description}` : ''}`,
    location: raw.pickup_address || 'Position GPS transmise',
    coords: hasCoords ? [lat, lng] : null,
    price: formatPriceDzd(raw.price_dzd),
    status: raw.status,
    statusLabel: MECHANIC_STATUS_LABELS_FR[raw.status] || raw.status,
    diagnosticNote: raw.diagnostic_note || '',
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

export const mechanicService = {
  async getMyProfile() {
    return apiClient.get('/mechanics/me/');
  },

  async updateMyProfile(payload) {
    return apiClient.patch('/mechanics/me/', payload);
  },

  async updateAvailability(isOnline) {
    return apiClient.patch('/mechanics/me/', { is_online: isOnline });
  },

  async listRequests() {
    const data = await apiClient.get('/mechanic/requests/');
    const items = Array.isArray(data) ? data : data?.results || [];
    return items.map(normalizeMechanicRequest);
  },

  async updateRequestStatus(requestId, status, note = '') {
    const data = await apiClient.patch(`/mechanic/requests/${requestId}/status/`, {
      status,
      note
    });
    return normalizeMechanicRequest(data);
  },

  async respondToRequest(requestId, status, note = '') {
    return this.updateRequestStatus(requestId, status, note);
  },

  async updateDiagnostic(requestId, diagnosticNote) {
    const data = await apiClient.patch(`/mechanic/requests/${requestId}/diagnostic/`, {
      diagnostic_note: diagnosticNote
    });
    return normalizeMechanicRequest(data);
  },

  async listHistory() {
    const data = await apiClient.get('/mechanic/history/');
    const items = Array.isArray(data) ? data : data?.results || [];
    return items.map(normalizeMechanicRequest);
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
