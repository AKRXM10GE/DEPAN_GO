import { apiClient } from '../../../services/api/apiClient.js';
import { getInitials } from '../../../utils/formatters.js';

const PROBLEM_TO_BACKEND = {
  Batterie: 'BATTERY',
  Moteur: 'ENGINE',
  Pneu: 'TIRE',
  Carburant: 'FUEL',
  Autre: 'OTHER'
};

const PROBLEM_TO_FRONTEND = {
  BATTERY: 'Batterie',
  ENGINE: 'Moteur',
  TIRE: 'Pneu',
  FUEL: 'Carburant',
  OTHER: 'Autre'
};

export const STATUS_LABELS_FR = {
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

export const TERMINAL_REQUEST_STATUSES = ['REFUSED', 'COMPLETED', 'CANCELLED'];

export function toBackendProblemType(label) {
  return PROBLEM_TO_BACKEND[label] || 'OTHER';
}

export function toFrontendProblemLabel(code) {
  return PROBLEM_TO_FRONTEND[code] || code || 'Autre';
}

export function formatVehicleLabel(profile) {
  if (!profile) return '';
  return [
    profile.vehicle_brand,
    profile.vehicle_model,
    profile.vehicle_year,
    profile.vehicle_registration
  ]
    .filter(Boolean)
    .join(' · ');
}

export function parseVehicleLabel(text) {
  const parts = String(text || '')
    .split('·')
    .map((p) => p.trim())
    .filter(Boolean);
  const firstTokens = (parts[0] || '').split(/\s+/).filter(Boolean);
  const brand = firstTokens[0] || '';
  const model = firstTokens.slice(1).join(' ');
  const yearCandidate = parts.find((p) => /^\d{4}$/.test(p));
  const regCandidate = parts.find((p) => p !== parts[0] && p !== yearCandidate);
  return {
    vehicle_brand: brand,
    vehicle_model: model,
    vehicle_year: yearCandidate ? Number(yearCandidate) : null,
    vehicle_registration: regCandidate || ''
  };
}

export function formatPriceDzd(value) {
  if (value == null || value === '') return 'Sur devis';
  const num = Number(value);
  if (Number.isNaN(num)) return String(value);
  return `${Math.round(num).toLocaleString('fr-FR')} DA`;
}

export function normalizeProvider(raw, type) {
  const isDepanneur = type === 'depanneur';
  const name = raw.business_name || (isDepanneur ? 'Dépanneur DépanneGo' : 'Mécanicien DépanneGo');
  const lat = raw.latitude != null ? Number(raw.latitude) : null;
  const lng = raw.longitude != null ? Number(raw.longitude) : null;
  const hasCoords = lat !== null && lng !== null && !Number.isNaN(lat) && !Number.isNaN(lng);

  return {
    id: raw.id,
    type,
    providerType: isDepanneur ? 'DEPANNEUR' : 'MECHANIC',
    name,
    job: isDepanneur
      ? raw.truck_type || 'Dépanneur agréé'
      : raw.specialty || 'Mécanicien & diagnostic',
    vehicle: raw.vehicle_description || raw.truck_type || 'Atelier mobile',
    license: raw.commune ? `${raw.commune}${raw.city ? `, ${raw.city}` : ''}` : raw.city || 'Alger',
    city: raw.city || raw.commune || 'Alger',
    address: raw.address || [raw.commune, raw.city].filter(Boolean).join(', ') || 'Alger',
    distance: '—',
    eta: '—',
    rating: raw.rating_average != null ? Number(raw.rating_average).toFixed(1) : '0.0',
    reviewsCount: Number(raw.total_reviews || 0),
    price: formatPriceDzd(raw.base_price),
    basePrice: raw.base_price != null ? Number(raw.base_price) : null,
    pricePerKm: raw.price_per_km != null ? Number(raw.price_per_km) : null,
    phone: raw.phone || '',
    phoneDisplay: raw.phone || 'Non renseigné',
    available: Boolean(raw.is_available && raw.is_online),
    isOnline: Boolean(raw.is_online),
    allowsDirectRequest:
      raw.allows_direct_request !== undefined ? Boolean(raw.allows_direct_request) : true,
    initials: getInitials(name),
    photo: null,
    coords: hasCoords ? [lat, lng] : null,
    services: [],
    bio: raw.description || 'Professionnel vérifié sur DépanneGo.'
  };
}

export function normalizeServiceRequest(raw) {
  if (!raw) return null;
  return {
    id: raw.id,
    referenceCode: raw.reference_code,
    driverId: raw.driver_id,
    providerType: raw.provider_type,
    providerId: raw.provider_id,
    providerName: raw.provider_name || 'Professionnel',
    requestMode: raw.request_mode,
    problemType: raw.problem_type,
    problemLabel: toFrontendProblemLabel(raw.problem_type),
    vehicleLabel: raw.vehicle_label || '',
    issueDescription: raw.issue_description || '',
    pickupLatitude: raw.pickup_latitude != null ? Number(raw.pickup_latitude) : null,
    pickupLongitude: raw.pickup_longitude != null ? Number(raw.pickup_longitude) : null,
    pickupAddress: raw.pickup_address || '',
    priceDzd: raw.price_dzd,
    priceFormatted: formatPriceDzd(raw.price_dzd),
    status: raw.status,
    statusLabel: STATUS_LABELS_FR[raw.status] || raw.status,
    diagnosticNote: raw.diagnostic_note || '',
    createdAt: raw.created_at,
    updatedAt: raw.updated_at,
    acceptedAt: raw.accepted_at,
    completedAt: raw.completed_at,
    cancelledAt: raw.cancelled_at
  };
}

export const driverService = {
  async getDriverProfile() {
    return apiClient.get('/drivers/me/');
  },

  async updateDriverProfile(payload) {
    return apiClient.patch('/drivers/me/', payload);
  },

  async updateAccountMe(payload) {
    return apiClient.patch('/auth/me/', payload);
  },

  async listDepanneurs() {
    const data = await apiClient.get('/depanneurs/');
    const items = Array.isArray(data) ? data : data?.results || [];
    return items.map((item) => normalizeProvider(item, 'depanneur'));
  },

  async listMechanics() {
    const data = await apiClient.get('/mechanics/');
    const items = Array.isArray(data) ? data : data?.results || [];
    return items.map((item) => normalizeProvider(item, 'mecanicien'));
  },

  async listServices() {
    const data = await apiClient.get('/services/');
    return Array.isArray(data) ? data : data?.results || [];
  },

  async listProviderServices(providerId) {
    if (!providerId) return [];
    const data = await apiClient.get(`/providers/${providerId}/services/`);
    return Array.isArray(data) ? data : data?.results || [];
  },

  async createAssistanceRequest({
    providerType,
    providerId,
    problem,
    vehicle,
    description,
    location,
    coords
  }) {
    const [lat, lng] = coords || [36.7538, 3.0588];
    const data = await apiClient.post('/driver/requests/', {
      provider_type: providerType,
      provider_id: providerId,
      problem_type: toBackendProblemType(problem),
      vehicle_label: vehicle || '',
      issue_description: description || '',
      pickup_latitude: Number(lat).toFixed(6),
      pickup_longitude: Number(lng).toFixed(6),
      pickup_address: location || 'Alger Centre'
    });
    return normalizeServiceRequest(data);
  },

  async listRequests() {
    const data = await apiClient.get('/driver/requests/');
    const items = Array.isArray(data) ? data : data?.results || [];
    return items.map(normalizeServiceRequest);
  },

  async listRequestHistory() {
    const data = await apiClient.get('/driver/requests/history/');
    const items = Array.isArray(data) ? data : data?.results || [];
    return items.map(normalizeServiceRequest);
  },

  async getRequestDetail(requestId) {
    const data = await apiClient.get(`/driver/requests/${requestId}/`);
    return normalizeServiceRequest(data);
  },

  async cancelRequest(requestId, note = '') {
    const data = await apiClient.post(`/driver/requests/${requestId}/cancel/`, { note });
    return normalizeServiceRequest(data);
  },

  async getTracking(requestId) {
    return apiClient.get(`/tracking/${requestId}/`);
  },

  async submitRating(serviceRequestId, { rating, comment }) {
    return apiClient.post('/reviews/', {
      service_request_id: serviceRequestId,
      rating,
      comment: comment || ''
    });
  },

  async getProviderReviews(providerId) {
    const data = await apiClient.get(`/reviews/providers/${providerId}/`);
    return Array.isArray(data) ? data : data?.results || [];
  }
};
