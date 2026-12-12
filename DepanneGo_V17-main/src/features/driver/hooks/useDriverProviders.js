import { useEffect, useMemo, useState } from 'react';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { fetchRoute } from '../../../services/maps/osrmService.js';
import { etaToSeconds } from '../../../utils/formatters.js';

export function useDriverProviders() {
  const {
    allDepanneurs,
    allMechanics,
    allProviders,
    providersLoading,
    providersError,
    refreshProviders,
    driverLocation,
    driverCenter,
    selectedProvider
  } = useAppData();

  const [search, setSearch] = useState('');
  const [onlyAvailable, setOnlyAvailable] = useState(false);
  const [depanneurRouteMetrics, setDepanneurRouteMetrics] = useState({});

  useEffect(() => {
    let cancelled = false;

    const computeFrom = async (origin) => {
      const entries = await Promise.all(
        allDepanneurs.map(async (provider) => {
          if (!provider.coords) return null;
          try {
            const route = await fetchRoute(origin, provider.coords, { overview: 'false' });
            return [
              provider.id,
              {
                durationSeconds: route.duration,
                distanceMeters: route.distance
              }
            ];
          } catch {
            return null;
          }
        })
      );
      if (!cancelled) {
        setDepanneurRouteMetrics(Object.fromEntries(entries.filter(Boolean)));
      }
    };

    if (allDepanneurs.length === 0) return undefined;

    if (driverCenter) {
      computeFrom(driverCenter);
    } else if (typeof navigator !== 'undefined' && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => computeFrom([position.coords.latitude, position.coords.longitude]),
        () => {},
        { enableHighAccuracy: true, timeout: 12000, maximumAge: 30000 }
      );
    }

    return () => {
      cancelled = true;
    };
  }, [driverLocation, driverCenter, allDepanneurs]);

  const filteredDepanneurs = useMemo(() => {
    return allDepanneurs
      .map((provider) => {
        const route = depanneurRouteMetrics[provider.id];
        return route
          ? {
              ...provider,
              eta: `${Math.max(1, Math.ceil(route.durationSeconds / 60))} min`,
              distance: `${(route.distanceMeters / 1000).toFixed(1).replace('.', ',')} km`,
              routeDurationSeconds: route.durationSeconds
            }
          : { ...provider, routeDurationSeconds: etaToSeconds(provider.eta) };
      })
      .filter((provider) => {
        const matchText = `${provider.name} ${provider.job} ${provider.city} ${provider.license}`
          .toLowerCase()
          .includes(search.toLowerCase());
        const matchAvail = onlyAvailable ? provider.available : true;
        return matchText && matchAvail;
      })
      .sort((a, b) => a.routeDurationSeconds - b.routeDurationSeconds);
  }, [search, onlyAvailable, depanneurRouteMetrics, allDepanneurs]);

  const filteredMechanics = useMemo(
    () =>
      allMechanics.filter((p) => {
        const matchText = `${p.name} ${p.job} ${p.city} ${p.license}`
          .toLowerCase()
          .includes(search.toLowerCase());
        const matchAvail = onlyAvailable ? p.available : true;
        return matchText && matchAvail;
      }),
    [search, onlyAvailable, allMechanics]
  );

  const mechanicAllowsRequest = Boolean(selectedProvider?.allowsDirectRequest);

  const mapProviders = useMemo(
    () => allProviders.filter((p) => Array.isArray(p.coords) && p.coords.length === 2),
    [allProviders]
  );

  return {
    search,
    setSearch,
    onlyAvailable,
    setOnlyAvailable,
    filteredDepanneurs,
    filteredMechanics,
    mechanicAllowsRequest,
    mapProviders,
    providersLoading,
    providersError,
    refreshProviders
  };
}
