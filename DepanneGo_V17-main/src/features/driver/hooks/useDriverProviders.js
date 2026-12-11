import { useEffect, useMemo, useState } from 'react';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { MECHANIC_PROVIDERS } from '../../../services/api/mockData.js';
import { fetchRoute } from '../../../services/maps/osrmService.js';
import { etaToSeconds } from '../../../utils/formatters.js';
import { isAlgiersProvider } from '../../../utils/geoFilters.js';

export function useDriverProviders() {
  const { allDepanneurs, allMechanics, allProviders, driverLocation, driverCenter, selectedProvider } = useAppData();

  const [search, setSearch] = useState('');
  const [onlyAvailable, setOnlyAvailable] = useState(false);
  const [depanneurRouteMetrics, setDepanneurRouteMetrics] = useState({});

  // Calcule les vraies durées routières depuis la position GPS du conducteur.
  useEffect(() => {
    let cancelled = false;

    const computeFrom = async (origin) => {
      const providersInAlgiers = allDepanneurs.filter(isAlgiersProvider);
      const entries = await Promise.all(
        providersInAlgiers.map(async (provider) => {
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

    if (driverCenter) {
      computeFrom(driverCenter);
    } else if (typeof navigator !== 'undefined' && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => computeFrom([position.coords.latitude, position.coords.longitude]),
        () => {
          // GPS refusé : conservation des temps de démonstration.
        },
        { enableHighAccuracy: true, timeout: 12000, maximumAge: 30000 }
      );
    }

    return () => {
      cancelled = true;
    };
  }, [driverLocation, driverCenter, allDepanneurs]);

  const filteredDepanneurs = useMemo(() => {
    return allDepanneurs
      .filter(isAlgiersProvider)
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
        const matchText = `${provider.name} ${provider.job} ${provider.city}`.toLowerCase().includes(search.toLowerCase());
        const matchAvail = onlyAvailable ? provider.available : true;
        return matchText && matchAvail;
      })
      .sort((a, b) => a.routeDurationSeconds - b.routeDurationSeconds);
  }, [search, onlyAvailable, depanneurRouteMetrics, allDepanneurs]);

  const filteredMechanics = useMemo(
    () =>
      allMechanics.filter((p) => {
        const matchText = `${p.name} ${p.job} ${p.city}`.toLowerCase().includes(search.toLowerCase());
        const matchAvail = onlyAvailable ? p.available : true;
        return matchText && matchAvail;
      }),
    [search, onlyAvailable, allMechanics]
  );

  const mechanicAllowsRequest = useMemo(() => {
    const idx = MECHANIC_PROVIDERS.findIndex((m) => m.id === selectedProvider?.id);
    return idx === -1 ? true : idx < 2;
  }, [selectedProvider]);

  const mapProviders = useMemo(
    () => allProviders.filter((p) => p.type !== 'depanneur' || isAlgiersProvider(p)),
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
    mapProviders
  };
}
