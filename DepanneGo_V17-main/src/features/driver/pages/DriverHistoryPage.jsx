import React, { useEffect } from 'react';
import { Truck } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { TERMINAL_REQUEST_STATUSES } from '../services/driverService.js';

export default function DriverHistoryPage() {
  const {
    historyList,
    requestsLoading,
    refreshDriverRequests,
    setActiveRequest,
    setRatingRequest,
    allProviders,
    setSelectedProvider
  } = useAppData();
  const { go } = useNavigation();

  useEffect(() => {
    refreshDriverRequests();
  }, [refreshDriverRequests]);

  const handleOpenRequest = (item) => {
    const req = item.raw;
    if (!req) return;
    const provider = allProviders.find((p) => p.id === req.providerId);
    if (provider) setSelectedProvider(provider);

    if (req.status === 'COMPLETED') {
      setRatingRequest(req);
      go('rating');
    } else if (!TERMINAL_REQUEST_STATUSES.includes(req.status)) {
      setActiveRequest(req);
      go(req.providerType === 'DEPANNEUR' ? 'depanneur-live-tracking' : 'tracking');
    }
  };

  return (
    <>
      <PageHeader title="Historique" backTarget="home" />
      <div className="page">
        <h1>Mes interventions</h1>
        {requestsLoading && historyList.length === 0 && (
          <p className="muted">Chargement de vos interventions...</p>
        )}
        {!requestsLoading && historyList.length === 0 && (
          <p className="empty">Aucune intervention enregistrée pour le moment.</p>
        )}
        {historyList.map((item) => (
          <div
            className="history-item"
            key={item.id}
            onClick={() => handleOpenRequest(item)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => e.key === 'Enter' && handleOpenRequest(item)}
            style={{ cursor: 'pointer' }}
          >
            <div className="history-icon">
              <Truck size={19} />
            </div>
            <div>
              <b>{item.title}</b>
              <small>
                {item.referenceCode || item.id} · {item.date} · {item.status}
              </small>
            </div>
            <span>{item.price}</span>
          </div>
        ))}
      </div>
    </>
  );
}
