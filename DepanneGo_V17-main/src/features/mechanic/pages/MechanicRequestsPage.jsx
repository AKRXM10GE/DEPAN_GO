import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { ROLES } from '../../../constants/roles.js';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import MechanicRequestCard from '../components/MechanicRequestCard.jsx';
import { useMechanicWorkspace } from '../hooks/useMechanicWorkspace.js';

export default function MechanicRequestsPage() {
  const { setChatRequestId } = useAppData();
  const { go } = useNavigation();
  const {
    workerRequests,
    loading,
    error,
    busyId,
    acceptRequest,
    refuseRequest,
    updateStatus,
    saveDiagnostic,
    sendGpsUpdate
  } = useMechanicWorkspace();

  const handleOpenChat = (req) => {
    setChatRequestId(req.id);
    go('chat');
  };

  return (
    <>
      <PageHeader title={`Section ${ROLES.MECHANIC}`} backTarget="worker-home" />
      <div className="page">
        <div className="eyebrow">SECTION {ROLES.MECHANIC.toUpperCase()}</div>
        <h1>Demandes reçues</h1>

        {loading && <p className="muted">Chargement des demandes...</p>}
        {error && <p className="empty">{error}</p>}
        {!loading && !error && workerRequests.length === 0 && (
          <p className="empty">Aucune demande mécanique active pour le moment.</p>
        )}

        <div className="cards-grid-responsive">
          {workerRequests.map((req) => (
            <MechanicRequestCard
              key={req.id}
              req={req}
              busy={busyId === req.id}
              onAccept={acceptRequest}
              onRefuse={refuseRequest}
              onAdvanceStatus={updateStatus}
              onSaveDiagnostic={saveDiagnostic}
              onSendGps={sendGpsUpdate}
              onOpenChat={handleOpenChat}
            />
          ))}
        </div>
      </div>
    </>
  );
}
