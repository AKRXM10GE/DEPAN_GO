import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { ROLES } from '../../../constants/roles.js';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import DepanneurRequestCard from '../components/DepanneurRequestCard.jsx';
import { useDepanneurWorkspace } from '../hooks/useDepanneurWorkspace.js';

export default function DepanneurRequestsPage() {
  const { setChatRequestId } = useAppData();
  const { go } = useNavigation();
  const {
    workerRequests,
    loading,
    error,
    busyId,
    acceptRequest,
    refuseRequest,
    markEnRoute,
    markCompleted,
    sendGpsUpdate
  } = useDepanneurWorkspace();

  const handleOpenChat = (req) => {
    setChatRequestId(req.id);
    go('chat');
  };

  return (
    <>
      <PageHeader title={`Section ${ROLES.DEPANNEUR}`} backTarget="worker-home" />
      <div className="page">
        <div className="eyebrow">SECTION {ROLES.DEPANNEUR.toUpperCase()}</div>
        <h1>Demandes reçues</h1>

        {loading && <p className="muted">Chargement des demandes...</p>}
        {error && <p className="empty">{error}</p>}
        {!loading && !error && workerRequests.length === 0 && (
          <p className="empty">Aucune demande d'assistance active pour le moment.</p>
        )}

        <div className="cards-grid-responsive">
          {workerRequests.map((req) => (
            <DepanneurRequestCard
              key={req.id}
              req={req}
              busy={busyId === req.id}
              onAccept={acceptRequest}
              onRefuse={refuseRequest}
              onMarkEnRoute={markEnRoute}
              onMarkCompleted={markCompleted}
              onSendGps={sendGpsUpdate}
              onOpenChat={handleOpenChat}
            />
          ))}
        </div>
      </div>
    </>
  );
}
