import { ALL_ROLES, ROLES, WORKER_ROLES } from '../../constants/roles.js';

export const PUBLIC_ROUTES = ['splash', 'onboarding', 'login', 'signup'];

export const ROUTE_ROLES = {
  // Public
  splash: ALL_ROLES,
  onboarding: ALL_ROLES,
  login: ALL_ROLES,
  signup: ALL_ROLES,

  // Driver (Conducteur)
  home: [ROLES.DRIVER],
  'gps-map-only': [ROLES.DRIVER],
  providers: [ROLES.DRIVER],
  'provider-detail': [ROLES.DRIVER],
  'depanneur-live-tracking': [ROLES.DRIVER],
  'provider-call': [ROLES.DRIVER],
  mechanics: [ROLES.DRIVER],
  request: [ROLES.DRIVER],
  'request-confirm': [ROLES.DRIVER],
  tracking: [ROLES.DRIVER],
  rating: [ROLES.DRIVER],
  profile: [ROLES.DRIVER],
  history: [ROLES.DRIVER],
  favorites: [ROLES.DRIVER],
  payments: [ROLES.DRIVER],
  privacy: [ROLES.DRIVER],
  help: [ROLES.DRIVER],

  // Shared authenticated
  chat: [ROLES.DRIVER, ...WORKER_ROLES],
  'profile-edit': [ROLES.DRIVER, ...WORKER_ROLES],
  notifications: ALL_ROLES,

  // Worker (Dépanneur & Mécanicien)
  'worker-home': WORKER_ROLES,
  'worker-requests': WORKER_ROLES,
  'worker-history': WORKER_ROLES,
  'worker-profile': WORKER_ROLES,

  // Admin
  'admin-dashboard': [ROLES.ADMIN],
  'admin-employees': [ROLES.ADMIN],
  'admin-search': [ROLES.ADMIN],
  'admin-employee-detail': [ROLES.ADMIN],
  'admin-performance': [ROLES.ADMIN],
  'admin-employee-add': [ROLES.ADMIN],
  'admin-employee-edit': [ROLES.ADMIN],
  'admin-services': [ROLES.ADMIN],
  'admin-history': [ROLES.ADMIN],
  'admin-profile': [ROLES.ADMIN]
};

export const isPublicRoute = (screen) => PUBLIC_ROUTES.includes(screen);

export const getDefaultRouteForRole = (role) => {
  if (role === ROLES.ADMIN) return 'admin-dashboard';
  if (WORKER_ROLES.includes(role)) return 'worker-home';
  return 'home';
};

export const isRouteAuthorized = (screen, role) => {
  if (isPublicRoute(screen)) return true;
  const allowed = ROUTE_ROLES[screen];
  if (!allowed) return false;
  return allowed.includes(role);
};
