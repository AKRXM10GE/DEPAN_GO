import { useMemo } from 'react';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { DEPANNAGE_PROVIDERS } from '../../../services/api/mockData.js';
import { isAlgiersProvider } from '../../../utils/geoFilters.js';
import { depanneurService } from '../services/depanneurService.js';

export function useDepanneurWorkspace() {
  const { workerRequests, setWorkerRequests, workerOnline, setWorkerOnline } = useAppData();
  const { notify } = useToast();

  const selfProvider = useMemo(
    () => DEPANNAGE_PROVIDERS.find(isAlgiersProvider) || DEPANNAGE_PROVIDERS[0],
    []
  );

  const mapPoints = useMemo(() => {
    const self = selfProvider && {
      ...selfProvider,
      coords: [36.7215, 3.183],
      id: `self-${selfProvider.id}`,
      kind: 'dep',
      isSelf: true,
      name: `Vous · ${selfProvider.name}`,
      popupLines: ['Dépanneur · Bab Ezzouar', workerOnline ? 'En ligne · prêt à intervenir' : 'Hors ligne']
    };
    const clients = workerRequests
      .filter((r) => r.status !== 'refused' && r.coords)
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
    await depanneurService.updateAvailability(next);
    setWorkerOnline(next);
    notify(next ? 'Vous êtes maintenant En ligne' : 'Vous êtes passé Hors ligne');
  };

  const acceptRequest = async (req) => {
    await depanneurService.respondToRequest(req.id, 'accepted');
    setWorkerRequests((list) =>
      list.map((item) => (item.id === req.id ? { ...item, status: 'accepted' } : item))
    );
    notify(`Demande de ${req.clientName} acceptée !`);
  };

  const refuseRequest = async (req) => {
    await depanneurService.respondToRequest(req.id, 'refused');
    setWorkerRequests((list) =>
      list.map((item) => (item.id === req.id ? { ...item, status: 'refused' } : item))
    );
    notify(`Demande de ${req.clientName} refusée`);
  };

  return {
    selfProvider,
    workerRequests,
    workerOnline,
    mapPoints,
    toggleOnline,
    acceptRequest,
    refuseRequest
  };
}
