import React, { useEffect, useMemo, useState } from 'react';
import { MessageCircle, Phone } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { fetchRoute } from '../../../services/maps/osrmService.js';
import { formatDuration } from '../../../utils/formatters.js';
import {
  STATUS_LABELS_FR,
  TERMINAL_REQUEST_STATUSES,
  driverService
} from '../services/driverService.js';

const STATUS_PROGRESS_PERCENT = {
  PENDING: 20,
  ACCEPTED: 45,
  EN_ROUTE: 75,
  COMPLETED: 100,
  CANCELLED: 100,
  REFUSED: 100
};

function haversineMeters([lat1, lon1], [lat2, lon2]) {
  const toRad = (deg) => (deg * Math.PI) / 180;
  const r = 6371000;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return r * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export default function LiveTrackingPage() {
  const {
    selectedProvider,
    activeRequest,
    setActiveRequest,
    setRatingRequest,
    driverCenter,
    driverLabel,
    refreshDriverRequests
  } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  const [trackingData, setTrackingData] = useState(null);
  const [estimatedEtaSec, setEstimatedEtaSec] = useState(null);
  const [estimatedDistanceKm, setEstimatedDistanceKm] = useState(null);
  const [cancelling, setCancelling] = useState(false);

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

  const pickupCoords = useMemo(() => {
    if (activeRequest?.pickupLatitude != null && activeRequest?.pickupLongitude != null) {
      return [activeRequest.pickupLatitude, activeRequest.pickupLongitude];
    }
    return driverCenter || null;
  }, [activeRequest?.pickupLatitude, activeRequest?.pickupLongitude, driverCenter]);

  const currentStatus = trackingData?.current_status || activeRequest?.status || 'PENDING';
  const progressPercent = STATUS_PROGRESS_PERCENT[currentStatus] || 20;

  useEffect(() => {
    if (TERMINAL_REQUEST_STATUSES.includes(currentStatus)) {
      setEstimatedEtaSec(0);
      setEstimatedDistanceKm(0);
      return undefined;
    }

    const providerCoords = liveProvider?.coords;
    if (!Array.isArray(providerCoords) || !Array.isArray(pickupCoords)) {
      setEstimatedEtaSec(null);
      setEstimatedDistanceKm(null);
      return undefined;
    }

    let cancelled = false;
    fetchRoute(providerCoords, pickupCoords, { overview: 'false' })
      .then((route) => {
        if (cancelled) return;
        setEstimatedEtaSec(Math.max(60, Math.round(route.duration)));
        setEstimatedDistanceKm((route.distance / 1000).toFixed(1));
      })
      .catch(() => {
        if (cancelled) return;
        const meters = haversineMeters(providerCoords, pickupCoords);
        // Fallback ~35 km/h urban speed
        const fallbackSec = Math.max(60, Math.round((meters / 1000 / 35) * 3600));
        setEstimatedEtaSec(fallbackSec);
        setEstimatedDistanceKm((meters / 1000).toFixed(1));
      });

    return () => {
      cancelled = true;
    };
  }, [currentStatus, liveProvider?.coords, pickupCoords]);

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
            <span className="eta-label">
              {estimatedDistanceKm !== null && !TERMINAL_REQUEST_STATUSES.includes(currentStatus)
                ? `ARRIVÉE ESTIMÉE · ${estimatedDistanceKm} KM`
                : 'ARRIVÉE ESTIMÉE'}
            </span>
            <div className="eta-timer-row">
              <span className="eta-big-digits">
                {estimatedEtaSec !== null ? formatDuration(estimatedEtaSec) : '—'}
              </span>
              <span className="eta-unit">{estimatedEtaSec !== null ? 'MIN' : ''}</span>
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
                setRatingRequest(activeRequest);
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
