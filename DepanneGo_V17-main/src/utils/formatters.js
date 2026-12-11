export const formatDuration = (sec) => {
  const m = String(Math.floor(sec / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  return `${m}:${s}`;
};

export const etaToSeconds = (eta = '') => {
  const minutes = Number.parseInt(String(eta), 10);
  return Number.isFinite(minutes) ? minutes * 60 : Number.POSITIVE_INFINITY;
};

export const getInitials = (name = 'DG') => {
  const parts = String(name).trim().split(/\s+/);
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  return (parts[0] || 'DG').slice(0, 2).toUpperCase();
};

export const getFirstName = (name = '') => {
  const clean = String(name).trim();
  if (!clean) return 'Utilisateur';
  return clean.split(/\s+/)[0];
};
