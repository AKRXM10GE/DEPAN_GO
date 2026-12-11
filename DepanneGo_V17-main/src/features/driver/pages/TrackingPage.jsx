import React from 'react';
import { MessageCircle, Phone } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';

const TRACKING_STEPS = [
  'Demande en attente',
  'Demande acceptée',
  'Dépanneur en route',
  'Véhicule pris en charge',
  'Arrivé au garage',
  'Réparation en cours',
  'Réparation terminée'
];

export default function TrackingPage() {
  const { selectedProvider, activeRequestId, trackingStep, setTrackingStep } = useAppData();
  const { go } = useNavigation();

  return (
    <>
      <PageHeader title="Suivre ma demande" backTarget="request-confirm" />
      <div className="page">
        <div className="live-status">
          <i /> SYNCHRONISÉE · {activeRequestId} <b>{selectedProvider.eta}</b>
        </div>

        <div className="tracking-centered-wrap">
          <div className="tracking-card tracking-card-spaced">
            <div className="tracking-person">
              <Avatar src={selectedProvider.photo} initials={selectedProvider.initials} />
              <div>
                <b>{selectedProvider.name}</b>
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

            <div className="timeline-steps">
              {TRACKING_STEPS.map((st, idx) => (
                <button
                  type="button"
                  key={st}
                  className={`timeline-step ${idx <= trackingStep ? 'done' : ''} ${
                    idx === trackingStep ? 'current' : ''
                  }`}
                  onClick={() => setTrackingStep(idx)}
                >
                  <span className="step-dot">{idx < trackingStep ? '✓' : idx + 1}</span>
                  <span>{st}</span>
                </button>
              ))}
            </div>

            <div className="diagnostic-box">
              <small>DIAGNOSTIC DU MÉCANICIEN</small>
              <p>
                Batterie probablement déchargée. Évitez de redémarrer à répétition ; le technicien testera le circuit de charge dès son arrivée.
              </p>
            </div>
          </div>

          <div className="admin-actions">
            <PrimaryButton onClick={() => go('chat')}>
              <MessageCircle size={17} /> Écrire au professionnel
            </PrimaryButton>
            <PrimaryButton outline onClick={() => go('rating')}>
              Terminer & Évaluer
            </PrimaryButton>
          </div>
        </div>
      </div>
    </>
  );
}
