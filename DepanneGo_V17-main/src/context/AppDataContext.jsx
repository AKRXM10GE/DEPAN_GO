import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { ROLES } from '../constants/roles.js';
import {
  TERMINAL_REQUEST_STATUSES,
  driverService,
  formatVehicleLabel
} from '../features/driver/services/driverService.js';
import { notificationService } from '../features/shared/services/notificationService.js';
import { storageService } from '../services/storage/storageService.js';
import { useAuth } from './AuthContext.jsx';
import { useToast } from './ToastContext.jsx';

const AppDataContext = createContext(null);

export function AppDataProvider({ children }) {
  const { isAuthenticated, role, userProfile, setUserProfile, adminProfile } = useAuth();
  const { notify } = useToast();
  const saved = useMemo(() => storageService.loadAppState(), []);

  const [driverLocation, setDriverLocation] = useState(saved.driverLocation || null);
  const driverCenter = driverLocation?.coords || null;
  const driverLabel = driverLocation?.name || '';

  const [allDepanneurs, setAllDepanneurs] = useState([]);
  const [allMechanics, setAllMechanics] = useState([]);
  const [providersLoading, setProvidersLoading] = useState(false);
  const [providersError, setProvidersError] = useState('');
  const allProviders = useMemo(
    () => [...allDepanneurs, ...allMechanics],
    [allDepanneurs, allMechanics]
  );

  const [selectedProvider, setSelectedProvider] = useState(null);
  const [favorites, setFavorites] = useState(saved.favorites || []);

  const [driverProfileData, setDriverProfileData] = useState(null);
  const [problem, setProblem] = useState('Batterie');
  const [vehicleInput, setVehicleInput] = useState('');
  const [issueDescription, setIssueDescription] = useState('');
  const [trackingStep, setTrackingStep] = useState(0);
  const [activeRequest, setActiveRequestState] = useState(null);
  const [ratingRequest, setRatingRequest] = useState(null);
  const [chatRequestId, setChatRequestId] = useState(null);
  const [activeRequestId, setActiveRequestId] = useState('');

  const setActiveRequest = useCallback((nextReq) => {
    setActiveRequestState((prev) => {
      const resolved = typeof nextReq === 'function' ? nextReq(prev) : nextReq;
      if (resolved && TERMINAL_REQUEST_STATUSES.includes(resolved.status)) {
        return null;
      }
      return resolved;
    });
  }, []);

  const [driverRequests, setDriverRequests] = useState([]);
  const [driverHistory, setDriverHistory] = useState([]);
  const [requestsLoading, setRequestsLoading] = useState(false);
  const [unreadNotificationsCount, setUnreadNotificationsCount] = useState(0);

  const [selectedEmployeeId, setSelectedEmployeeId] = useState(null);

  const historyList = useMemo(() => {
    const deduped = new Map();
    for (const req of [...driverRequests, ...driverHistory]) {
      if (req?.id) {
        deduped.set(req.id, req);
      }
    }
    return Array.from(deduped.values()).map((req) => ({
      id: req.id,
      referenceCode: req.referenceCode,
      title: `${req.problemLabel} · ${req.providerName}`,
      date: req.createdAt
        ? new Date(req.createdAt).toLocaleDateString('fr-FR', {
            day: '2-digit',
            month: 'long',
            year: 'numeric'
          })
        : '—',
      status: req.statusLabel,
      rawStatus: req.status,
      price: req.priceFormatted,
      raw: req
    }));
  }, [driverRequests, driverHistory]);

  useEffect(() => {
    setActiveRequestId(activeRequest?.referenceCode || '');
  }, [activeRequest]);

  const refreshProviders = useCallback(async () => {
    setProvidersLoading(true);
    setProvidersError('');
    try {
      const [deps, mechs] = await Promise.all([
        driverService.listDepanneurs(),
        driverService.listMechanics()
      ]);
      setAllDepanneurs(deps);
      setAllMechanics(mechs);
      setSelectedProvider((prev) => {
        if (!prev) return deps[0] || mechs[0] || null;
        return [...deps, ...mechs].find((p) => p.id === prev.id) || prev;
      });
    } catch (error) {
      setProvidersError(error?.message || 'Impossible de charger les prestataires.');
    } finally {
      setProvidersLoading(false);
    }
  }, []);

  const refreshDriverRequests = useCallback(async () => {
    if (!isAuthenticated || role !== ROLES.DRIVER) return;
    setRequestsLoading(true);
    try {
      const [allRequestsList, historyItems] = await Promise.all([
        driverService.listRequests(),
        driverService.listRequestHistory()
      ]);
      const activeOnly = allRequestsList.filter(
        (r) => r && !TERMINAL_REQUEST_STATUSES.includes(r.status)
      );
      setDriverRequests(allRequestsList);
      setDriverHistory(historyItems);
      setActiveRequestState((prev) => {
        if (prev) {
          const updated = activeOnly.find((r) => r.id === prev.id);
          if (updated) return updated;
        }
        return activeOnly[0] || null;
      });
    } catch {
      // handled per-page if needed
    } finally {
      setRequestsLoading(false);
    }
  }, [isAuthenticated, role]);

  const refreshUnreadNotifications = useCallback(async () => {
    if (!isAuthenticated) {
      setUnreadNotificationsCount(0);
      return;
    }
    try {
      const data = await notificationService.getUnreadCount();
      setUnreadNotificationsCount(Number(data?.unread_count || 0));
    } catch {
      // ignore background poll failures
    }
  }, [isAuthenticated]);

  useEffect(() => {
    if (!isAuthenticated) {
      setAllDepanneurs([]);
      setAllMechanics([]);
      setSelectedProvider(null);
      setDriverProfileData(null);
      setDriverRequests([]);
      setDriverHistory([]);
      setActiveRequestState(null);
      setRatingRequest(null);
      setChatRequestId(null);
      setUnreadNotificationsCount(0);
      return;
    }

    refreshUnreadNotifications();

    if (role === ROLES.DRIVER) {
      refreshProviders();
      refreshDriverRequests();
      driverService
        .getDriverProfile()
        .then((profile) => {
          setDriverProfileData(profile);
          const formatted = formatVehicleLabel(profile);
          if (formatted) {
            setVehicleInput(formatted);
            setUserProfile((prev) => ({ ...prev, vehicle: formatted }));
          }
        })
        .catch(() => {});
    }
  }, [
    isAuthenticated,
    role,
    refreshProviders,
    refreshDriverRequests,
    refreshUnreadNotifications,
    setUserProfile
  ]);

  useEffect(() => {
    if (!isAuthenticated) return;
    storageService.saveAppState({
      role,
      userProfile,
      favorites,
      adminProfile,
      driverLocation
    });
  }, [isAuthenticated, role, userProfile, favorites, adminProfile, driverLocation]);

  const toggleFavorite = (id) => {
    setFavorites((prev) => {
      const exists = prev.includes(id);
      notify(exists ? 'Retiré des favoris' : 'Ajouté aux favoris');
      return exists ? prev.filter((x) => x !== id) : [...prev, id];
    });
  };

  return (
    <AppDataContext.Provider
      value={{
        driverLocation,
        setDriverLocation,
        driverCenter,
        driverLabel,
        allDepanneurs,
        allMechanics,
        allProviders,
        providersLoading,
        providersError,
        refreshProviders,
        selectedProvider,
        setSelectedProvider,
        favorites,
        toggleFavorite,
        driverProfileData,
        setDriverProfileData,
        problem,
        setProblem,
        vehicleInput,
        setVehicleInput,
        issueDescription,
        setIssueDescription,
        trackingStep,
        setTrackingStep,
        activeRequest,
        setActiveRequest,
        ratingRequest,
        setRatingRequest,
        chatRequestId,
        setChatRequestId,
        activeRequestId,
        setActiveRequestId,
        driverRequests,
        driverHistory,
        requestsLoading,
        refreshDriverRequests,
        historyList,
        unreadNotificationsCount,
        refreshUnreadNotifications,
        selectedEmployeeId,
        setSelectedEmployeeId
      }}
    >
      {children}
    </AppDataContext.Provider>
  );
}

export function useAppData() {
  const ctx = useContext(AppDataContext);
  if (!ctx) throw new Error('useAppData must be used within AppDataProvider');
  return ctx;
}
