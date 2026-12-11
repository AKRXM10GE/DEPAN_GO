import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { ROLES } from '../../../constants/roles.js';
import DepanneurRequestCard from '../components/DepanneurRequestCard.jsx';
import { useDepanneurWorkspace } from '../hooks/useDepanneurWorkspace.js';

export default function DepanneurRequestsPage() {
  const { workerRequests, acceptRequest, refuseRequest } = useDepanneurWorkspace();

  return (
    <>
      <PageHeader title={`Section ${ROLES.DEPANNEUR}`} backTarget="worker-home" />
      <div className="page">
        <div className="eyebrow">SECTION {ROLES.DEPANNEUR.toUpperCase()}</div>
        <h1>Demandes reçues</h1>

        <div className="cards-grid-responsive">
          {workerRequests.map((req) => (
            <DepanneurRequestCard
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
