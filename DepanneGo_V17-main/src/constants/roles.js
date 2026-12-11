export const ROLES = {
  DRIVER: 'Conducteur',
  DEPANNEUR: 'Dépanneur',
  MECHANIC: 'Mécanicien',
  ADMIN: 'Administrateur'
};

export const ALL_ROLES = [
  ROLES.DRIVER,
  ROLES.DEPANNEUR,
  ROLES.MECHANIC,
  ROLES.ADMIN
];

export const WORKER_ROLES = [ROLES.DEPANNEUR, ROLES.MECHANIC];

export const isWorkerRole = (role) => WORKER_ROLES.includes(role);
