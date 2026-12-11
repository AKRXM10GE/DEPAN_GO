import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { LocateFixed, AlertCircle, Layers } from 'lucide-react';
import { PORTRAITS } from '../../constants/photos.js';
import { fetchRoute, buildPath, pointAt } from '../../services/maps/osrmService.js';
import MapErrorBoundary from './MapErrorBoundary.jsx';

const DEFAULT_CENTER = [36.7538, 3.0588]; // Alger Centre par défaut

// Fonds de carte nets (tuiles Retina @2x)
const TILES = {
  clair: {
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    subdomains: 'abc'
  },
  // CARTO exige maintenant une clé API : on assombrit les tuiles OpenStreetMap avec un filtre CSS
  sombre: {
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    subdomains: 'abc',
    className: 'dg-tiles-dark'
  }
};

const escapeHtml = (s = '') =>
  String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export default function InteractiveMap(props) {
  return (
    <MapErrorBoundary>
      <MapInner {...props} />
    </MapErrorBoundary>
  );
}

function MapInner({
  small = false,
  tall = false,
  providers = [],
  selectedProvider = null,
  onSelectProvider = null,
  showRoute = false,
  customCenter = null,
  customLabel = '',
  live = true,
  userOnly = false,
  hideUser = false
}) {
  const hostRef = useRef(null);
  const mapRef = useRef(null);
  const tileRef = useRef(null);
  const userMarkerRef = useRef(null);
  const markersLayerRef = useRef(null);
  const routeLayerRef = useRef(null);
  const onSelectRef = useRef(onSelectProvider);
  onSelectRef.current = onSelectProvider;

  const [ready, setReady] = useState(false);
  const [tilesLoaded, setTilesLoaded] = useState(false);
  const [style, setStyle] = useState('clair');
  const [status, setStatus] = useState('Chargement de la carte…');
  const [gpsActive, setGpsActive] = useState(false);
  const [gpsNotice, setGpsNotice] = useState('');
  const [userCoords, setUserCoords] = useState(customCenter || DEFAULT_CENTER);
  // position arrondie (~100 m) : on ne recalcule les trajets que si on bouge vraiment
  const userCoordsKey = userCoords.map((v) => v.toFixed(3)).join(',');

  // 1) Création de la carte (une seule fois)
  useEffect(() => {
    if (!hostRef.current) return undefined;
    let watchId = null;
    const initialPos = customCenter || DEFAULT_CENTER;

    const map = L.map(hostRef.current, {
      zoomControl: false,
      scrollWheelZoom: !small,
      attributionControl: true,
      fadeAnimation: true,
      zoomAnimation: true
    }).setView(initialPos, 13);
    mapRef.current = map;

    L.control.zoom({ position: 'bottomright' }).addTo(map);
    // On retire le préfixe « 🇺🇦 Leaflet » (seule la mention OpenStreetMap, obligatoire, reste)
    map.attributionControl.setPrefix(false);

    const userIcon = L.divIcon({
      className: 'dg-map-marker',
      html: '<span class="dg-user-dot"><i></i></span>',
      iconSize: [22, 22],
      iconAnchor: [11, 11]
    });
    userMarkerRef.current = L.marker(initialPos, { icon: userIcon, zIndexOffset: 1000 });
    if (!hideUser) userMarkerRef.current.addTo(map);
    userMarkerRef.current.bindPopup(`<b>${escapeHtml(customLabel || 'Vous êtes ici')}</b>`);

    markersLayerRef.current = L.layerGroup().addTo(map);
    setReady(true);
    setStatus('Carte active');

    // La carte peut être créée dans un conteneur qui s'anime : on recalcule sa taille
    const ro = new ResizeObserver(() => {
      try {
        map.invalidateSize();
      } catch {
        /* ignore */
      }
    });
    ro.observe(hostRef.current);

    if (!customCenter && navigator.geolocation) {
      watchId = navigator.geolocation.watchPosition(
        (pos) => {
          const liveCoords = [pos.coords.latitude, pos.coords.longitude];
          if (!Number.isFinite(liveCoords[0]) || !Number.isFinite(liveCoords[1])) return;
          setUserCoords(liveCoords);
          setGpsActive(true);
          setGpsNotice('');
          userMarkerRef.current?.setLatLng(liveCoords);
          setStatus('GPS actif · position détectée');
        },
        () => {
          setGpsActive(false);
          setStatus('Position par défaut · Alger Centre');
        },
        { enableHighAccuracy: true, maximumAge: 15000, timeout: 10000 }
      );
    }

    return () => {
      ro.disconnect();
      if (watchId !== null) navigator.geolocation.clearWatch(watchId);
      map.remove();
      mapRef.current = null;
      setReady(false);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 1 bis) Position choisie par le conducteur (barre de recherche) : on déplace le point bleu
  const centerKey = customCenter ? customCenter.join(',') : '';
  const hadCenterRef = useRef(Boolean(customCenter));
  useEffect(() => {
    if (!ready) return;
    if (customCenter) {
      hadCenterRef.current = true;
      setUserCoords(customCenter);
      userMarkerRef.current?.setLatLng(customCenter);
      userMarkerRef.current?.setPopupContent(`<b>${escapeHtml(customLabel || 'Votre position')}</b>`);
      if (customLabel) setStatus(`Position : ${customLabel}`);
    } else if (hadCenterRef.current) {
      hadCenterRef.current = false;
      setUserCoords(DEFAULT_CENTER);
      userMarkerRef.current?.setLatLng(DEFAULT_CENTER);
      setStatus('Position par défaut · Alger Centre');
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, centerKey, customLabel]);

  // 2) Fond de carte (clair / sombre)
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    if (tileRef.current) map.removeLayer(tileRef.current);
    setTilesLoaded(false);
    const t = TILES[style];
    const layer = L.tileLayer(t.url, {
      maxZoom: 19,
      subdomains: t.subdomains,
      attribution: t.attribution,
      className: t.className || ''
    });
    layer.on('load', () => setTilesLoaded(true));
    layer.on('tileerror', () => setStatus('Connexion Internet requise pour la carte'));
    layer.addTo(map);
    tileRef.current = layer;
  }, [ready, style]);

  // 3) Marqueurs + itinéraire (se met à jour dès que la carte est prête)
  useEffect(() => {
    const map = mapRef.current;
    const layer = markersLayerRef.current;
    if (!ready || !map || !layer) return;

    layer.clearLayers();
    if (routeLayerRef.current) {
      map.removeLayer(routeLayerRef.current);
      routeLayerRef.current = null;
    }

    const list = userOnly ? [] : providers.length > 0 ? providers : selectedProvider ? [selectedProvider] : [];
    const boundsPoints = hideUser ? [] : [userCoords];

    list.forEach((p, i) => {
      if (!p.coords) return;
      const isSelected = selectedProvider && selectedProvider.id === p.id;
      const photo = PORTRAITS.get(p.photo) || p.photo;
      const kind = p.kind || (p.type === 'mecanicien' ? 'meca' : 'dep');
      const badge = p.badge || (kind === 'meca' ? '🔧' : kind === 'client' ? '🆘' : '🚛');
      const icon = L.divIcon({
        className: 'dg-map-marker',
        html: `<div class="dg-pro-pin ${isSelected ? 'is-active' : ''} ${kind === 'meca' ? 'is-meca' : ''} ${kind === 'client' ? 'is-client' : ''} ${p.isSelf ? 'is-self' : ''}" style="animation-delay:${i * 70}ms">
                 <img src="${photo}" alt="" onerror="this.style.display='none'"/>
                 <span class="dg-pin-badge">${badge}</span>
               </div>`,
        iconSize: [44, 52],
        iconAnchor: [22, 50],
        popupAnchor: [0, -46]
      });

      const marker = L.marker(p.coords, { icon, riseOnHover: true, dgId: p.id, zIndexOffset: p.isSelf ? 900 : 0 }).addTo(layer);
      marker.bindPopup(
        p.popupLines
          ? `<div class="dg-popup"><strong>${escapeHtml(p.name)}</strong>${p.popupLines
              .map((l, k) => (k === p.popupLines.length - 1 ? `<em>${escapeHtml(l)}</em>` : `<span>${escapeHtml(l)}</span>`))
              .join('')}</div>`
          : `<div class="dg-popup">
          <strong>${escapeHtml(p.name)}</strong>
          <span>${escapeHtml(p.city)} · ★ ${escapeHtml(p.rating)}</span>
          <em>${escapeHtml(p.eta)} · ${escapeHtml(p.price)}</em>
        </div>`,
        { closeButton: false }
      );
      marker.on('mouseover', () => marker.openPopup());
      marker.on('click', () => onSelectRef.current && onSelectRef.current(p));
      boundsPoints.push(p.coords);
    });

    let cancelled = false;
    let raf = 0;
    const movers = [];

    const tick = (now) => {
      movers.forEach((m) => {
        if (!m.path) return;
        const elapsed = (now - m.startedAt) / 1000;
        let d;
        if (m.mode === 'arrive') {
          d = Math.min(m.path.total, elapsed * m.speed);
        } else {
          const span = m.path.total * 0.75;
          const x = (elapsed * m.speed) % (span * 2);
          d = x < span ? x : span * 2 - x;
        }
        m.marker.setLatLng(pointAt(m.path, d));
        if (m.onTick) m.onTick(d);
      });
      raf = requestAnimationFrame(tick);
    };

    const markerById = {};
    layer.eachLayer((mk) => {
      if (mk.options.dgId) markerById[mk.options.dgId] = mk;
    });

    if (showRoute && selectedProvider?.coords) {
      const target = selectedProvider.coords;
      routeLayerRef.current = L.polyline([target, userCoords], {
        color: '#00C27A',
        weight: 4,
        opacity: 0.6,
        dashArray: '6 10',
        className: 'dg-route-preview'
      }).addTo(map);

      fetchRoute(target, userCoords)
        .then((route) => {
          if (cancelled || !mapRef.current) return;
          if (routeLayerRef.current) mapRef.current.removeLayer(routeLayerRef.current);
          const done = L.polyline([route.points[0]], { color: '#8A95A5', weight: 5, opacity: 0.6 });
          routeLayerRef.current = L.layerGroup([
            L.polyline(route.points, { color: '#0B3D2C', weight: 9, opacity: 0.3 }),
            L.polyline(route.points, { color: '#00C27A', weight: 5, opacity: 1, className: 'dg-route-line' }),
            done
          ]).addTo(mapRef.current);

          const path = buildPath(route.points);
          const marker = markerById[selectedProvider.id];
          if (!marker) return;
          const speed = path.total / 90;
          const realSpeed = route.distance / Math.max(route.duration, 1);
          let lastStatus = 0;
          movers.push({
            marker,
            path,
            speed,
            mode: 'arrive',
            startedAt: performance.now(),
            onTick: (d) => {
              const now = performance.now();
              if (now - lastStatus < 500) return;
              lastStatus = now;
              const left = Math.max(0, path.total - d);
              const idx = path.cum.findIndex((c) => c >= d);
              done.setLatLngs(path.points.slice(0, Math.max(1, idx)));
              if (left < 30) setStatus(`${selectedProvider.name.split(' ')[0]} est arrivé`);
              else
                setStatus(
                  `En route · ${(left / 1000).toFixed(1)} km · ${Math.max(1, Math.round(left / realSpeed / 60))} min`
                );
            }
          });
        })
        .catch(() => setStatus('Itinéraire indisponible (connexion)'));
    }

    if (live) {
      list.slice(0, 8).forEach((p, i) => {
        if (!p.coords || p.kind === 'client' || p.isSelf || (showRoute && selectedProvider?.id === p.id)) return;
        const marker = markerById[p.id];
        if (!marker) return;
        fetchRoute(p.coords, userCoords)
          .then((route) => {
            if (cancelled) return;
            const path = buildPath(route.points);
            movers.push({
              marker,
              path,
              speed: 22 + (i % 4) * 6,
              mode: 'roam',
              startedAt: performance.now() - i * 4000
            });
          })
          .catch(() => {});
      });
    }

    raf = requestAnimationFrame(tick);

    const frame = () => {
      try {
        const size = map.getSize();
        const visible = size.x > 0 && size.y > 0 && document.visibilityState === 'visible';
        if (boundsPoints.length > 1 || (hideUser && boundsPoints.length === 1)) {
          const b = L.latLngBounds(boundsPoints.length === 1 ? [boundsPoints[0], boundsPoints[0]] : boundsPoints).pad(0.25);
          if (visible) map.flyToBounds(b, { maxZoom: 14, duration: 0.8 });
          else map.fitBounds(b, { maxZoom: 14, animate: false });
        } else if (visible) {
          map.flyTo(userCoords, 16, { duration: 0.8 });
        } else {
          map.setView(userCoords, 16, { animate: false });
        }
      } catch {
        try {
          map.setView(userCoords, 13, { animate: false });
        } catch {
          /* carte pas prête */
        }
      }
    };
    map.invalidateSize();
    frame();

    return () => {
      cancelled = true;
      cancelAnimationFrame(raf);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, providers, selectedProvider, showRoute, userCoordsKey, live, userOnly]);

  const handleRecenter = () => {
    if (!navigator.geolocation) {
      setGpsNotice('Géolocalisation non supportée — position par défaut (Alger Centre).');
      mapRef.current?.setView(DEFAULT_CENTER, 14);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const coords = [pos.coords.latitude, pos.coords.longitude];
        setUserCoords(coords);
        setGpsActive(true);
        setGpsNotice('');
        userMarkerRef.current?.setLatLng(coords);
        try {
          mapRef.current?.flyTo(coords, 15, { duration: 0.9 });
        } catch {
          mapRef.current?.setView(coords, 15);
        }
        setStatus('Centré sur votre position');
      },
      () => {
        setGpsActive(false);
        setGpsNotice('Autorisation GPS refusée — position par défaut (Alger Centre).');
        mapRef.current?.setView(DEFAULT_CENTER, 14);
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  };

  return (
    <div className="map-wrapper">
      <div className={`map-shell ${small ? 'map-small' : ''} ${tall ? 'map-tall' : ''} ${tilesLoaded ? 'is-loaded' : ''}`}>
        <div ref={hostRef} className="leaflet-map" />
        <div className="map-skeleton" aria-hidden="true" />
        <div className="map-tools">
          <button
            type="button"
            className="map-locate"
            onClick={() => setStyle((s) => (s === 'clair' ? 'sombre' : 'clair'))}
            title="Changer le fond de carte"
            aria-label="Changer le fond de carte"
          >
            <Layers size={17} />
          </button>
          <button
            type="button"
            className="map-locate"
            onClick={handleRecenter}
            title="Centrer sur ma position"
            aria-label="Centrer sur ma position"
          >
            <LocateFixed size={17} />
          </button>
        </div>
        <span className="map-status">
          <i className={gpsActive ? 'gps-on' : ''} />
          {status}
        </span>
      </div>
      {gpsNotice && (
        <div className="gps-fallback-banner">
          <AlertCircle size={14} />
          <span>{gpsNotice}</span>
        </div>
      )}
    </div>
  );
}
