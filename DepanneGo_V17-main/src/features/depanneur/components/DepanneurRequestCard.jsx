import React from 'react';
import Avatar from '../../../components/common/Avatar.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';

export default function DepanneurRequestCard({
  req,
  busy = false,
  onAccept,
  onRefuse,
  onMarkEnRoute,
  onMarkCompleted,
  onSendGps,
  onOpenChat
}) {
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
          <strong>Localisation :</strong> {req.location} {req.time ? `(${req.time})` : ''}
        </p>
        <p>
          <strong>Statut :</strong> <span className="green-text">{req.statusLabel}</span>
        </p>
      </div>

      {Array.isArray(req.coords) && (
        <InteractiveMap small customCenter={req.coords} customLabel={`Position de ${req.clientName}`} />
      )}

      {req.status === 'PENDING' && (
        <div className="admin-actions">
          <button
            type="button"
            className="btn btn-red"
            disabled={busy}
            onClick={() => onRefuse(req)}
          >
            REFUSER
          </button>
          <button type="button" className="btn" disabled={busy} onClick={() => onAccept(req)}>
            ACCEPTER
          </button>
        </div>
      )}

      {req.status === 'ACCEPTED' && (
        <div className="admin-actions">
          <button type="button" className="btn" disabled={busy} onClick={() => onSendGps(req)}>
            ENVOYER GPS
          </button>
          <button
            type="button"
            className="btn"
            disabled={busy}
            onClick={() => onMarkEnRoute(req)}
          >
            EN ROUTE
          </button>
        </div>
      )}

      {req.status === 'EN_ROUTE' && (
        <div className="admin-actions">
          <button type="button" className="btn" disabled={busy} onClick={() => onSendGps(req)}>
            ENVOYER GPS
          </button>
          <button
            type="button"
            className="btn"
            disabled={busy}
            onClick={() => onMarkCompleted(req)}
          >
            TERMINER
          </button>
        </div>
      )}

      {onOpenChat && (
        <div className="admin-actions" style={{ marginTop: 8 }}>
          <button type="button" className="btn btn-outline" onClick={() => onOpenChat(req)}>
            DISCUTER AVEC LE CLIENT
          </button>
        </div>
      )}
    </div>
  );
}
