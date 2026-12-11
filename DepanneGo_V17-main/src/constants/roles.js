export const ROLES = {
  DRIVER: 'Conducteur',
  DEPANNEUR: 'Dépanneur',
  MECHANIC: 'Mécanicien',
  ADMIN: 'Administrateur'
};

export const BACKEND_ROLES = {
  DRIVER: 'DRIVER',
  DEPANNEUR: 'DEPANNEUR',
  MECHANIC: 'MECHANIC',
  ADMIN: 'ADMIN'
};

export const ALL_ROLES = [
  ROLES.DRIVER,
  ROLES.DEPANNEUR,
  ROLES.MECHANIC,
  ROLES.ADMIN
];

export const PUBLIC_SIGNUP_ROLES = [
  ROLES.DRIVER,
  ROLES.DEPANNEUR,
  ROLES.MECHANIC
];

export const WORKER_ROLES = [ROLES.DEPANNEUR, ROLES.MECHANIC];

export const isWorkerRole = (role) => WORKER_ROLES.includes(role);

const FRONTEND_TO_BACKEND_ROLE = {
  [ROLES.DRIVER]: BACKEND_ROLES.DRIVER,
  [ROLES.DEPANNEUR]: BACKEND_ROLES.DEPANNEUR,
  [ROLES.MECHANIC]: BACKEND_ROLES.MECHANIC,
  [ROLES.ADMIN]: BACKEND_ROLES.ADMIN
};

const BACKEND_TO_FRONTEND_ROLE = {
  [BACKEND_ROLES.DRIVER]: ROLES.DRIVER,
  [BACKEND_ROLES.DEPANNEUR]: ROLES.DEPANNEUR,
  [BACKEND_ROLES.MECHANIC]: ROLES.MECHANIC,
  [BACKEND_ROLES.ADMIN]: ROLES.ADMIN
};

export const toBackendRole = (role) => {
  if (!role) return BACKEND_ROLES.DRIVER;
  if (BACKEND_TO_FRONTEND_ROLE[role]) return role;
  return FRONTEND_TO_BACKEND_ROLE[role] || BACKEND_ROLES.DRIVER;
};

export const toFrontendRole = (backendRole) => {
  if (!backendRole) return ROLES.DRIVER;
  if (FRONTEND_TO_BACKEND_ROLE[backendRole]) return backendRole;
  return BACKEND_TO_FRONTEND_ROLE[String(backendRole).toUpperCase()] || ROLES.DRIVER;
};
