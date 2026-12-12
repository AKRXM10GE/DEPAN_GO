import React, { useEffect, useState } from 'react';
import Avatar from '../../../components/common/Avatar.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import { MECHANIC_NEXT_STEPS } from '../services/mechanicService.js';

export default function MechanicRequestCard({
  req,
  busy = false,
  onAccept,
  onRefuse,
  onAdvanceStatus,
  onSaveDiagnostic,
  onSendGps,
  onOpenChat
}) {
  const [diagDraft, setDiagDraft] = useState(req.diagnosticNote || '');

  useEffect(() => {
    setDiagDraft(req.diagnosticNote || '');
  }, [req.diagnosticNote]);

  const nextSteps = MECHANIC_NEXT_STEPS[req.status] || [];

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

      {req.status !== 'PENDING' && (
        <>
          <label className="field" style={{ marginTop: 10 }}>
            <span>NOTE DE DIAGNOSTIC</span>
            <textarea
              rows="2"
              placeholder="Saisir le diagnostic mécanique..."
              value={diagDraft}
              onChange={(e) => setDiagDraft(e.target.value)}
            />
          </label>
          <div className="admin-actions">
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => onSaveDiagnostic(req, diagDraft)}
            >
              DIAGNOSTIC
            </button>
            <button type="button" className="btn" disabled={busy} onClick={() => onSendGps(req)}>
              ENVOYER GPS
            </button>
          </div>
          {nextSteps.length > 0 && (
            <div className="admin-actions" style={{ marginTop: 8, flexWrap: 'wrap' }}>
              {nextSteps.map((step) => (
                <button
                  type="button"
                  key={step.status}
                  className="btn"
                  disabled={busy}
                  onClick={() => onAdvanceStatus(req, step.status, `Statut mis à jour : ${step.label}`)}
                >
                  {step.label}
                </button>
              ))}
            </div>
          )}
        </>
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
