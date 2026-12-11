import React, { useEffect } from 'react';
import { MessageCircle, Phone } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { formatDuration } from '../../../utils/formatters.js';

export default function LiveTrackingPage() {
  const { selectedProvider, driverCenter, driverLabel, liveCountdownSec, setLiveCountdownSec } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  useEffect(() => {
    const timer = setInterval(() => {
      setLiveCountdownSec((prev) => (prev > 1 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [setLiveCountdownSec]);

  const progressPercent = Math.max(12, Math.min(100, Math.round((liveCountdownSec / 342) * 72)));

  return (
    <>
      <PageHeader title="Suivi d’intervention" backTarget="provider-detail" />
      <div className="page live-arrival-page">
        <div className="live-arrival-hud">
          <div className="live-pill-badge">
            <span className="pulse-dot" />
            <span>LIVE TRACKING ACTIVE</span>
          </div>

          <div className="live-tracking-map">
            <InteractiveMap
              tall
              selectedProvider={selectedProvider}
              showRoute
              customCenter={driverCenter}
              customLabel={driverLabel}
            />
          </div>

          <div className="glass-eta-card">
            <span className="eta-label">ESTIMATED ARRIVAL</span>
            <div className="eta-timer-row">
              <span className="eta-big-digits">{formatDuration(liveCountdownSec)}</span>
              <span className="eta-unit">MIN</span>
            </div>
            <div className="eta-progress-track">
              <div className="eta-progress-fill" style={{ width: `${progressPercent}%` }} />
            </div>
          </div>

          <div className="glass-driver-card">
            <Avatar src={selectedProvider.photo} initials={selectedProvider.initials} large />
            <div className="glass-driver-info">
              <b>{selectedProvider.name}</b>
              <span className="driver-sub">
                {selectedProvider.vehicle.split('·')[0].trim()} •{' '}
                <strong className="green-text">{selectedProvider.rating} ★</strong>
              </span>
              <small className="driver-license">{selectedProvider.license}</small>
            </div>
            <div className="glass-driver-actions">
              <button
                type="button"
                className="circle-chat-btn"
                onClick={() => go('chat')}
                aria-label="Message"
              >
                <MessageCircle size={18} />
              </button>
              <button
                type="button"
                className="circle-call-btn"
                onClick={() => go('provider-call')}
                aria-label="Appeler"
              >
                <Phone size={18} />
              </button>
            </div>
          </div>

          <PrimaryButton
            onClick={() => {
              notify('Intervention confirmée.');
              go('home');
            }}
          >
            OK
          </PrimaryButton>

          <button
            type="button"
            className="cancel-assistance-link"
            onClick={() => {
              notify('Demande d’assistance annulée.');
              go('provider-detail');
            }}
          >
            CANCEL ASSISTANCE REQUEST
          </button>
        </div>
      </div>
    </>
  );
}
