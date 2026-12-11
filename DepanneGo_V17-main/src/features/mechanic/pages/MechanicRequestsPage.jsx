import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { ROLES } from '../../../constants/roles.js';
import MechanicRequestCard from '../components/MechanicRequestCard.jsx';
import { useMechanicWorkspace } from '../hooks/useMechanicWorkspace.js';

export default function MechanicRequestsPage() {
  const { workerRequests, acceptRequest, refuseRequest } = useMechanicWorkspace();

  return (
    <>
      <PageHeader title={`Section ${ROLES.MECHANIC}`} backTarget="worker-home" />
      <div className="page">
        <div className="eyebrow">SECTION {ROLES.MECHANIC.toUpperCase()}</div>
        <h1>Demandes reçues</h1>

        <div className="cards-grid-responsive">
          {workerRequests.map((req) => (
            <MechanicRequestCard
              key={req.id}
              req={req}
              onAccept={acceptRequest}
              onRefuse={refuseRequest}
            />
          ))}
        </div>
      </div>
    </>
  );
}
