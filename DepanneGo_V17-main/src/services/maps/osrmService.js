import L from 'leaflet';

const routeCache = new Map();

/**
 * Récupère un itinéraire routier OSRM (avec mise en cache en mémoire).
 * @param {[number, number]} from [lat, lng]
 * @param {[number, number]} to [lat, lng]
 * @param {{ overview?: 'full' | 'false', geometries?: string }} options
 */
export function fetchRoute(from, to, { overview = 'full', geometries = 'geojson' } = {}) {
  const key = `${from.join(',')}>${to.join(',')}@${overview}`;
  if (!routeCache.has(key)) {
    const query =
      overview === 'false'
        ? 'overview=false'
        : `overview=${overview}&geometries=${geometries}`;
    routeCache.set(
      key,
      fetch(
        `https://router.project-osrm.org/route/v1/driving/${from[1]},${from[0]};${to[1]},${to[0]}?${query}`
      )
        .then((r) => {
          if (!r.ok) throw new Error('Routing indisponible');
          return r.json();
        })
        .then((d) => {
          const r = d.routes?.[0];
          if (!r) throw new Error('no route');
          return {
            points: r.geometry?.coordinates ? r.geometry.coordinates.map(([lng, lat]) => [lat, lng]) : [],
            distance: r.distance,
            duration: r.duration
          };
        })
        .catch((e) => {
          routeCache.delete(key);
          throw e;
        })
    );
  }
  return routeCache.get(key);
}

export function buildPath(points) {
  const cum = [0];
  for (let i = 1; i < points.length; i++) {
    cum.push(cum[i - 1] + L.latLng(points[i - 1]).distanceTo(points[i]));
  }
  return { points, cum, total: cum[cum.length - 1] };
}

export function pointAt(path, d) {
  const { points, cum, total } = path;
  if (d <= 0) return points[0];
  if (d >= total) return points[points.length - 1];
  let i = 1;
  while (i < cum.length && cum[i] < d) i++;
  const t = (d - cum[i - 1]) / (cum[i] - cum[i - 1] || 1);
  const a = points[i - 1];
  const b = points[i];
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
}
