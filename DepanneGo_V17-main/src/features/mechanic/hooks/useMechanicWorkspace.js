import { useMemo } from 'react';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { MECHANIC_PROVIDERS } from '../../../services/api/mockData.js';
import { mechanicService } from '../services/mechanicService.js';

export function useMechanicWorkspace() {
  const { workerRequests, setWorkerRequests, workerOnline, setWorkerOnline } = useAppData();
  const { notify } = useToast();

  const selfProvider = useMemo(() => MECHANIC_PROVIDERS[0], []);

  const mapPoints = useMemo(() => {
    const self = selfProvider && {
      ...selfProvider,
      coords: [36.7525, 3.042],
      id: `self-${selfProvider.id}`,
      kind: 'meca',
      isSelf: true,
      name: `Vous · ${selfProvider.name}`,
      popupLines: ['Mécanicien · Alger Centre', workerOnline ? 'En ligne · prêt à intervenir' : 'Hors ligne']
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
    await mechanicService.updateAvailability(next);
    setWorkerOnline(next);
    notify(next ? 'Vous êtes maintenant En ligne' : 'Vous êtes passé Hors ligne');
  };

  const acceptRequest = async (req) => {
    await mechanicService.respondToRequest(req.id, 'accepted');
    setWorkerRequests((list) =>
      list.map((item) => (item.id === req.id ? { ...item, status: 'accepted' } : item))
    );
    notify(`Demande de ${req.clientName} acceptée !`);
  };

  const refuseRequest = async (req) => {
    await mechanicService.respondToRequest(req.id, 'refused');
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
