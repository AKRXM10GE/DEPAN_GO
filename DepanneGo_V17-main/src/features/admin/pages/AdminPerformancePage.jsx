import React, { useEffect, useState } from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { adminService } from '../services/adminService.js';

export default function AdminPerformancePage() {
  const [period, setPeriod] = useState('week');
  const [activity, setActivity] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    adminService
      .getDashboardActivity({ period })
      .then((res) => {
        if (active) setActivity(res);
      })
      .catch((err) => {
        if (active) setError(err?.message || 'Impossible de charger les analytiques.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [period]);

  const sumSeries = (arr) => (arr || []).reduce((acc, item) => acc + Number(item.count || 0), 0);

  return (
    <>
      <PageHeader title="Analytique d’activité" backTarget="admin-dashboard" />
      <div className="page">
        <h1>Activité de la plateforme</h1>

        <div className="role-pills four-roles" style={{ marginBottom: 16 }}>
          {[
            ['day', 'Jour'],
            ['week', 'Semaine'],
            ['month', 'Mois'],
            ['year', 'Année']
          ].map(([key, label]) => (
            <button
              type="button"
              key={key}
              className={period === key ? 'selected' : ''}
              onClick={() => setPeriod(key)}
            >
              {label}
            </button>
          ))}
        </div>

        {loading && <p className="muted">Chargement des séries d’activité...</p>}
        {error && <p className="empty">{error}</p>}

        {activity && (
          <>
            <p className="muted">
              Période : {activity.date_from} → {activity.date_to} ({activity.timezone})
            </p>
            <div className="cards-grid-responsive">
              <div className="admin-card">
                <b>Demandes créées</b>
                <div className="admin-stats">
                  <div>
                    <small>Total période</small>
                    <b>{sumSeries(activity.requests_created)}</b>
                  </div>
                </div>
              </div>
              <div className="admin-card">
                <b>Demandes terminées</b>
                <div className="admin-stats">
                  <div>
                    <small>Total période</small>
                    <b>{sumSeries(activity.requests_completed)}</b>
                  </div>
                </div>
              </div>
              <div className="admin-card">
                <b>Nouveaux utilisateurs</b>
                <div className="admin-stats">
                  <div>
                    <small>Total période</small>
                    <b>{sumSeries(activity.new_users)}</b>
                  </div>
                </div>
              </div>
              <div className="admin-card">
                <b>Nouveaux avis</b>
                <div className="admin-stats">
                  <div>
                    <small>Total période</small>
                    <b>{sumSeries(activity.new_reviews)}</b>
                  </div>
                </div>
              </div>
            </div>
            {activity.revenue && !activity.revenue.available && (
              <p className="muted" style={{ marginTop: 12 }}>
                Revenus : {activity.revenue.reason || 'Non disponible (aucun système de paiement intégré).'}
              </p>
            )}
          </>
        )}
      </div>
    </>
  );
}
