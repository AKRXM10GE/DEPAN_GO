import React, { useEffect, useRef, useState } from 'react';
import { MapPin, Search, LocateFixed, X, Loader2 } from 'lucide-react';
import { ALGIERS_PLACES, normalize } from '../../constants/algiersPlaces.js';

// Limites approximatives de la wilaya d'Alger (pour la recherche d'adresses)
const ALGIERS_VIEWBOX = '2.80,36.83,3.40,36.62';

/**
 * Barre de recherche de position du conducteur.
 * - suggestions instantanées : communes et quartiers d'Alger (fonctionne sans Internet)
 * - recherche d'adresse précise via OpenStreetMap (Nominatim), limitée à Alger
 * - bouton « Ma position GPS »
 */
export default function LocationPicker({ value, onChange }) {
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [remote, setRemote] = useState([]);
  const [loading, setLoading] = useState(false);
  const [gpsError, setGpsError] = useState('');
  const boxRef = useRef(null);

  // Ferme la liste quand on clique ailleurs
  useEffect(() => {
    const onDoc = (e) => {
      if (boxRef.current && !boxRef.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener('pointerdown', onDoc);
    return () => document.removeEventListener('pointerdown', onDoc);
  }, []);

  // Recherche d'adresse (≥ 3 lettres), avec un petit délai pour ne pas surcharger le service
  useEffect(() => {
    const q = query.trim();
    if (q.length < 3) {
      setRemote([]);
      return undefined;
    }
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      setLoading(true);
      fetch(
        `https://nominatim.openstreetmap.org/search?format=json&limit=5&countrycodes=dz&bounded=1&viewbox=${ALGIERS_VIEWBOX}&accept-language=fr&q=${encodeURIComponent(q)}`,
        { signal: ctrl.signal }
      )
        .then((r) => r.json())
        .then((rows) =>
          setRemote(
            rows.map((r) => ({
              name: r.display_name.split(',').slice(0, 3).join(','),
              coords: [Number(r.lat), Number(r.lon)]
            }))
          )
        )
        .catch(() => {})
        .finally(() => setLoading(false));
    }, 450);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [query]);

  const local = ALGIERS_PLACES.filter((p) => normalize(p.name).includes(normalize(query))).slice(0, query ? 6 : 8);

  const pick = (place) => {
    onChange(place);
    setQuery('');
    setOpen(false);
    setGpsError('');
  };

  const useGps = () => {
    if (!navigator.geolocation) {
      setGpsError('Géolocalisation non disponible sur cet appareil.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => pick({ name: 'Ma position GPS', coords: [pos.coords.latitude, pos.coords.longitude] }),
      () => setGpsError('Autorisation GPS refusée : choisissez votre quartier dans la liste.'),
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  return (
    <div className="loc-picker" ref={boxRef}>
      <div className={`loc-picker-bar ${open ? 'is-open' : ''}`}>
        <MapPin size={17} className="loc-picker-pin" />
        <div className="loc-picker-field">
          <small>Ma position</small>
          <input
            value={query}
            placeholder={value ? value.name : 'Choisir mon quartier ou une adresse à Alger…'}
            onFocus={() => setOpen(true)}
            onChange={(e) => {
              setQuery(e.target.value);
              setOpen(true);
            }}
          />
        </div>
        {loading ? <Loader2 size={16} className="loc-spin" /> : <Search size={16} className="loc-picker-search" />}
        {value && (
          <button type="button" className="loc-clear" onClick={() => onChange(null)} title="Revenir à la position par défaut">
            <X size={15} />
          </button>
        )}
      </div>

      {open && (
        <div className="loc-picker-menu">
          <button type="button" className="loc-item loc-gps" onClick={useGps}>
            <LocateFixed size={16} />
            <span>Utiliser ma position GPS</span>
          </button>
          {local.length > 0 && <div className="loc-section">Communes d’Alger</div>}
          {local.map((p) => (
            <button type="button" key={p.name} className="loc-item" onClick={() => pick(p)}>
              <MapPin size={15} />
              <span>{p.name}</span>
            </button>
          ))}
          {remote.length > 0 && <div className="loc-section">Adresses</div>}
          {remote.map((p, i) => (
            <button type="button" key={`${p.name}-${i}`} className="loc-item" onClick={() => pick(p)}>
              <Search size={15} />
              <span>{p.name}</span>
            </button>
          ))}
          {local.length === 0 && remote.length === 0 && !loading && (
            <div className="loc-empty">Aucun résultat à Alger pour « {query} »</div>
          )}
        </div>
      )}
      {gpsError && <p className="loc-error">{gpsError}</p>}
    </div>
  );
}
