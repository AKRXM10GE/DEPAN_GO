import React from 'react';
import { CheckCircle2, Truck } from 'lucide-react';
import { PageHeader } from '../../app/layouts/AppLayout.jsx';
import { getDefaultRouteForRole } from '../../app/routes/routeConfig.js';
import { useAppData } from '../../context/AppDataContext.jsx';
import { useAuth } from '../../context/AuthContext.jsx';

export default function NotificationsPage() {
  const { role } = useAuth();
  const { activeRequestId, selectedProvider } = useAppData();

  return (
    <>
      <PageHeader title="Notifications" backTarget={getDefaultRouteForRole(role)} />
      <div className="page">
        <h1>Notifications</h1>
        <div className="notification">
          <CheckCircle2 size={20} />
          <div>
            <b>Demande confirmée ({activeRequestId})</b>
            <p>Votre demande d'assistance routière a été prise en charge par {selectedProvider.name}.</p>
            <small>Il y a 5 min</small>
          </div>
        </div>
        <div className="notification">
          <Truck size={20} />
          <div>
            <b>Professionnel en route</b>
            <p>Arrivée estimée dans {selectedProvider.eta} sur votre position GPS.</p>
            <small>Il y a 2 min</small>
          </div>
        </div>
      </div>
    </>
  );
}
