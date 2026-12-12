import React, { useEffect, useMemo, useState } from 'react';
import { MessageCircle, Phone } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { formatDuration } from '../../../utils/formatters.js';
import {
  STATUS_LABELS_FR,
  TERMINAL_REQUEST_STATUSES,
  driverService
} from '../services/driverService.js';

export default function LiveTrackingPage() {
  const {
    selectedProvider,
    activeRequest,
    setActiveRequest,
    driverCenter,
    driverLabel,
    liveCountdownSec,
    setLiveCountdownSec,
    refreshDriverRequests
  } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  const [trackingData, setTrackingData] = useState(null);
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    const timer = setInterval(() => {
      setLiveCountdownSec((prev) => (prev > 1 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [setLiveCountdownSec]);

  useEffect(() => {
    if (!activeRequest?.id) return undefined;
    let active = true;

    const loadTracking = async () => {
      if (typeof document !== 'undefined' && document.visibilityState !== 'visible') return;
      try {
        const data = await driverService.getTracking(activeRequest.id);
        if (active) setTrackingData(data);
      } catch {
        // ignore transient poll errors
      }
    };

    loadTracking();
    const status = trackingData?.current_status || activeRequest.status;
    if (TERMINAL_REQUEST_STATUSES.includes(status)) return undefined;

    const interval = setInterval(loadTracking, 5000);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [activeRequest?.id, activeRequest?.status, trackingData?.current_status]);

  const liveProvider = useMemo(() => {
    if (!selectedProvider) return null;
    const loc = trackingData?.latest_provider_location;
    if (loc && loc.latitude != null && loc.longitude != null) {
      return {
        ...selectedProvider,
        coords: [Number(loc.latitude), Number(loc.longitude)]
      };
    }
    return selectedProvider;
  }, [selectedProvider, trackingData]);

  const currentStatus = trackingData?.current_status || activeRequest?.status || 'PENDING';
  const progressPercent = Math.max(12, Math.min(100, Math.round((liveCountdownSec / 342) * 72)));

  const handleCancel = async () => {
    if (!activeRequest?.id) {
      go('provider-detail');
      return;
    }
    setCancelling(true);
    try {
      const updated = await driverService.cancelRequest(activeRequest.id, 'Annulée par le conducteur');
      setActiveRequest(updated);
      await refreshDriverRequests();
      notify('Demande d’assistance annulée.');
      go('home');
    } catch (error) {
      notify(error?.message || "Impossible d'annuler cette demande.");
    } finally {
      setCancelling(false);
    }
  };

  return (
    <>
      <PageHeader title="Suivi d’intervention" backTarget="provider-detail" />
      <div className="page live-arrival-page">
        <div className="live-arrival-hud">
          <div className="live-pill-badge">
            <span className="pulse-dot" />
            <span>
              {activeRequest?.referenceCode ? `${activeRequest.referenceCode} · ` : ''}
              {STATUS_LABELS_FR[currentStatus] || currentStatus}
            </span>
          </div>

          <div className="live-tracking-map">
            <InteractiveMap
              tall
              selectedProvider={liveProvider}
              showRoute={Boolean(liveProvider?.coords)}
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

          {liveProvider && (
            <div className="glass-driver-card">
              <Avatar src={liveProvider.photo} initials={liveProvider.initials} large />
              <div className="glass-driver-info">
                <b>{liveProvider.name}</b>
                <span className="driver-sub">
                  {liveProvider.vehicle.split('·')[0].trim()} •{' '}
                  <strong className="green-text">{liveProvider.rating} ★</strong>
                </span>
                <small className="driver-license">{liveProvider.license}</small>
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
          )}

          <PrimaryButton
            onClick={() => {
              if (currentStatus === 'COMPLETED') {
                go('rating');
              } else {
                go('home');
              }
            }}
          >
            {currentStatus === 'COMPLETED' ? 'Évaluer le service' : 'OK'}
          </PrimaryButton>

          {!TERMINAL_REQUEST_STATUSES.includes(currentStatus) && (
            <button
              type="button"
              className="cancel-assistance-link"
              onClick={handleCancel}
              disabled={cancelling}
            >
              {cancelling ? 'ANNULATION...' : 'CANCEL ASSISTANCE REQUEST'}
            </button>
          )}
        </div>
      </div>
    </>
  );
}
