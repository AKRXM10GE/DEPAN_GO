import React, { useEffect, useState } from 'react';
import { MessageCircle, Phone } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import {
  STATUS_LABELS_FR,
  TERMINAL_REQUEST_STATUSES,
  driverService
} from '../services/driverService.js';

const MECHANIC_WORKFLOW_STEPS = [
  { status: 'PENDING', label: 'Demande en attente' },
  { status: 'ACCEPTED', label: 'Demande acceptée' },
  { status: 'EN_ROUTE', label: 'Mécanicien en route' },
  { status: 'VEHICLE_PICKED_UP', label: 'Véhicule pris en charge' },
  { status: 'AT_GARAGE', label: 'Arrivé au garage' },
  { status: 'REPAIRING', label: 'Réparation en cours' },
  { status: 'COMPLETED', label: 'Réparation terminée' }
];

export default function TrackingPage() {
  const { selectedProvider, activeRequest, activeRequestId, setRatingRequest } = useAppData();
  const { go } = useNavigation();

  const [tracking, setTracking] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!activeRequest?.id) return undefined;
    let active = true;
    setLoading(true);

    const fetchTracking = async () => {
      try {
        const data = await driverService.getTracking(activeRequest.id);
        if (active) setTracking(data);
      } catch {
        // handled silently on poll
      } finally {
        if (active) setLoading(false);
      }
    };

    fetchTracking();
    const status = tracking?.current_status || activeRequest.status;
    if (TERMINAL_REQUEST_STATUSES.includes(status)) return undefined;

    const timer = setInterval(fetchTracking, 5000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [activeRequest?.id, activeRequest?.status, tracking?.current_status]);

  const currentStatus = tracking?.current_status || activeRequest?.status || 'PENDING';
  const currentIdx = Math.max(
    0,
    MECHANIC_WORKFLOW_STEPS.findIndex((s) => s.status === currentStatus)
  );
  const diagnosticText =
    tracking?.diagnostic_note ||
    activeRequest?.diagnosticNote ||
    'Aucun diagnostic saisi pour le moment.';

  return (
    <>
      <PageHeader title="Suivre ma demande" backTarget="request-confirm" />
      <div className="page">
        <div className="live-status">
          <i /> {STATUS_LABELS_FR[currentStatus] || currentStatus} ·{' '}
          {tracking?.reference_code || activeRequest?.referenceCode || activeRequestId || '—'}{' '}
          <b>{selectedProvider?.eta || '—'}</b>
        </div>

        <div className="tracking-centered-wrap">
          <div className="tracking-card tracking-card-spaced">
            {selectedProvider && (
              <div className="tracking-person">
                <Avatar src={selectedProvider.photo} initials={selectedProvider.initials} />
                <div>
                  <b>{activeRequest?.providerName || selectedProvider.name}</b>
                  <small>
                    {selectedProvider.job} · ★ {selectedProvider.rating}
                  </small>
                </div>
                <button
                  type="button"
                  className="round-action"
                  onClick={() => go('provider-call')}
                  aria-label="Appeler"
                >
                  <Phone size={17} />
                </button>
              </div>
            )}

            {loading && !tracking && <p className="muted">Chargement du suivi...</p>}

            <div className="timeline-steps">
              {MECHANIC_WORKFLOW_STEPS.map((st, idx) => (
                <div
                  key={st.status}
                  className={`timeline-step ${idx <= currentIdx ? 'done' : ''} ${
                    idx === currentIdx ? 'current' : ''
                  }`}
                >
                  <span className="step-dot">{idx < currentIdx ? '✓' : idx + 1}</span>
                  <span>{st.label}</span>
                </div>
              ))}
            </div>

            <div className="diagnostic-box">
              <small>DIAGNOSTIC DU MÉCANICIEN</small>
              <p>{diagnosticText}</p>
            </div>
          </div>

          <div className="admin-actions">
            <PrimaryButton onClick={() => go('chat')}>
              <MessageCircle size={17} /> Écrire au professionnel
            </PrimaryButton>
            <PrimaryButton
              outline
              disabled={currentStatus !== 'COMPLETED'}
              onClick={() => {
                setRatingRequest(activeRequest);
                go('rating');
              }}
            >
              {currentStatus === 'COMPLETED' ? 'Terminer & Évaluer' : 'Évaluation après clôture'}
            </PrimaryButton>
          </div>
        </div>
      </div>
    </>
  );
}
