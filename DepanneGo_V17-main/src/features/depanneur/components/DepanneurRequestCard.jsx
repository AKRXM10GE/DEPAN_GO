import React from 'react';
import Avatar from '../../../components/common/Avatar.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';

export default function DepanneurRequestCard({ req, onAccept, onRefuse }) {
  return (
    <div className="admin-card">
      <div className="tracking-person">
        <Avatar src={req.avatar} initials={req.initials} />
        <div>
          <b>{req.clientName}</b>
          <small>{req.vehicle}</small>
        </div>
        <span className="eta">{req.price}</span>
      </div>

      <div className="req-details-list">
        <p>
          <strong>Panne :</strong> {req.issue}
        </p>
        <p>
          <strong>Localisation :</strong> {req.location} ({req.time})
        </p>
        <p>
          <strong>Statut :</strong>{' '}
          <span className="green-text">
            {req.status === 'accepted'
              ? 'Acceptée'
              : req.status === 'refused'
              ? 'Refusée'
              : 'En attente de réponse'}
          </span>
        </p>
      </div>

      <InteractiveMap small customCenter={req.coords} customLabel={`Position de ${req.clientName}`} />

      <div className="admin-actions">
        <button type="button" className="btn btn-red" onClick={() => onRefuse(req)}>
          REFUSER
        </button>
        <button type="button" className="btn" onClick={() => onAccept(req)}>
          ACCEPTER
        </button>
      </div>
    </div>
  );
}
