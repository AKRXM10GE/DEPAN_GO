import { useCallback, useEffect, useMemo, useState } from 'react';
import { ROLES } from '../../../constants/roles.js';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { getInitials } from '../../../utils/formatters.js';
import { APPROVAL_LABELS_FR, depanneurService } from '../services/depanneurService.js';

export function useDepanneurWorkspace() {
  const { isAuthenticated, role, userProfile } = useAuth();
  const { notify } = useToast();

  const [profile, setProfile] = useState(null);
  const [workerRequests, setWorkerRequests] = useState([]);
  const [historyList, setHistoryList] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState(null);

  const loadWorkspace = useCallback(async () => {
    if (!isAuthenticated || role !== ROLES.DEPANNEUR) return;
    setError('');
    try {
      const [me, reqs, hist] = await Promise.all([
        depanneurService.getMyProfile(),
        depanneurService.listRequests(),
        depanneurService.listHistory()
      ]);
      setProfile(me);
      setWorkerRequests(reqs);
      setHistoryList(hist);
      if (me?.id && me.approval_status === 'APPROVED') {
        depanneurService
          .getProviderReviews(me.id)
          .then(setReviews)
          .catch(() => {});
      }
    } catch (err) {
      setError(err?.message || 'Impossible de charger votre espace dépanneur.');
    } finally {
      setLoading(false);
    }
  }, [isAuthenticated, role]);

  useEffect(() => {
    loadWorkspace();
    if (!isAuthenticated || role !== ROLES.DEPANNEUR) return undefined;
    const timer = setInterval(loadWorkspace, 8000);
    return () => clearInterval(timer);
  }, [loadWorkspace, isAuthenticated, role]);

  const workerOnline = Boolean(profile?.is_online);
  const approvalStatus = profile?.approval_status || 'PENDING';
  const approvalLabel = APPROVAL_LABELS_FR[approvalStatus] || approvalStatus;

  const selfProvider = useMemo(() => {
    const displayName = profile?.business_name || userProfile.name || 'Dépanneur DépanneGo';
    const lat = profile?.latitude != null ? Number(profile.latitude) : null;
    const lng = profile?.longitude != null ? Number(profile.longitude) : null;
    const hasCoords = lat !== null && lng !== null && !Number.isNaN(lat) && !Number.isNaN(lng);

    return {
      id: profile?.id || 'self',
      name: displayName,
      initials: getInitials(displayName),
      photo: userProfile.avatar || null,
      coords: hasCoords ? [lat, lng] : null,
      commune: profile?.commune || 'Alger',
      city: profile?.city || 'Alger'
    };
  }, [profile, userProfile]);

  const mapPoints = useMemo(() => {
    const self = selfProvider.coords && {
      ...selfProvider,
      id: `self-${selfProvider.id}`,
      kind: 'dep',
      isSelf: true,
      name: `Vous · ${selfProvider.name}`,
      popupLines: [
        `Dépanneur · ${selfProvider.commune}`,
        workerOnline ? 'En ligne · prêt à intervenir' : 'Hors ligne'
      ]
    };
    const clients = workerRequests
      .filter((r) => r.status !== 'REFUSED' && Array.isArray(r.coords))
      .map((r) => ({
        id: `client-${r.id}`,
        kind: 'client',
        coords: r.coords,
        photo: r.avatar,
        name: r.clientName,
        popupLines: [`${r.issue} · ${r.location}`, `${r.price} · ${r.time}`]
      }));
    return self ? [self, ...clients] : clients;
  }, [selfProvider, workerRequests, workerOnline]);

  const toggleOnline = async () => {
    const next = !workerOnline;
    try {
      const updated = await depanneurService.updateAvailability(next);
      setProfile(updated);
      notify(next ? 'Vous êtes maintenant En ligne' : 'Vous êtes passé Hors ligne');
    } catch (err) {
      notify(err?.message || 'Impossible de modifier la disponibilité.');
    }
  };

  const updateStatus = async (req, nextStatus, successMsg) => {
    setBusyId(req.id);
    try {
      await depanneurService.updateRequestStatus(req.id, nextStatus);
      await loadWorkspace();
      notify(successMsg);
    } catch (err) {
      notify(err?.message || 'Action impossible pour cette demande.');
    } finally {
      setBusyId(null);
    }
  };

  const acceptRequest = (req) =>
    updateStatus(req, 'ACCEPTED', `Demande ${req.referenceCode} acceptée !`);

  const refuseRequest = (req) =>
    updateStatus(req, 'REFUSED', `Demande ${req.referenceCode} refusée`);

  const markEnRoute = (req) =>
    updateStatus(req, 'EN_ROUTE', `Trajet démarré pour ${req.referenceCode}`);

  const markCompleted = (req) =>
    updateStatus(req, 'COMPLETED', `Intervention ${req.referenceCode} terminée !`);

  const sendGpsUpdate = async (req) => {
    setBusyId(req.id);
    const fallbackLat = selfProvider.coords ? selfProvider.coords[0] : 36.7538;
    const fallbackLng = selfProvider.coords ? selfProvider.coords[1] : 3.0588;

    const submitCoords = async (lat, lng) => {
      try {
        await depanneurService.sendGpsLocation(req.id, lat, lng);
        notify(`Position GPS envoyée pour ${req.referenceCode}`);
      } catch (err) {
        notify(err?.message || "Impossible d'envoyer la position GPS.");
      } finally {
        setBusyId(null);
      }
    };

    if (typeof navigator !== 'undefined' && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => submitCoords(pos.coords.latitude, pos.coords.longitude),
        () => submitCoords(fallbackLat, fallbackLng),
        { enableHighAccuracy: true, timeout: 8000 }
      );
    } else {
      await submitCoords(fallbackLat, fallbackLng);
    }
  };

  return {
    profile,
    selfProvider,
    workerRequests,
    historyList,
    reviews,
    loading,
    error,
    busyId,
    workerOnline,
    approvalStatus,
    approvalLabel,
    mapPoints,
    reload: loadWorkspace,
    toggleOnline,
    acceptRequest,
    refuseRequest,
    markEnRoute,
    markCompleted,
    sendGpsUpdate
  };
}
