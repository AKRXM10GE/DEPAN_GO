import React, { useEffect, useState } from 'react';
import { ChevronRight, Search, Settings, UserRound, Users, Wrench } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { adminService } from '../services/adminService.js';

export default function AdminDashboardPage() {
  const { go } = useNavigation();
  const { notify } = useToast();

  const [stats, setStats] = useState(null);
  const [activity, setActivity] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [adminConfirm, setAdminConfirm] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    Promise.all([
      adminService.getDashboardStats(),
      adminService.getDashboardActivity({ period: 'week' })
    ])
      .then(([statsData, activityData]) => {
        if (!active) return;
        setStats(statsData);
        setActivity(activityData);
      })
      .catch((err) => {
        if (active) setError(err?.message || 'Impossible de charger les statistiques.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const totalPendingPros =
    (stats?.providers?.pending_depanneurs || 0) + (stats?.providers?.pending_mechanics || 0);
  const totalApprovedPros =
    (stats?.providers?.approved_depanneurs || 0) + (stats?.providers?.approved_mechanics || 0);
  const avgRating =
    stats?.reviews?.average_platform_rating != null
      ? Number(stats.reviews.average_platform_rating).toFixed(2)
      : '—';

  const handleExportJson = () => {
    const payload = JSON.stringify({ exported_at: new Date().toISOString(), stats, activity }, null, 2);
    const blob = new Blob([payload], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `depannego-admin-report-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    setAdminConfirm(false);
    notify('Rapport des statistiques exporté (JSON).');
  };

  return (
    <>
      <PageHeader title="Tableau de bord Administrateur" />
      <div className="page">
        <div className="eyebrow">ESPACE ADMINISTRATEUR · SUPERVISION</div>
        <h1>Tableau de bord</h1>

        {loading && <p className="muted">Chargement des statistiques de la plateforme...</p>}
        {error && <p className="empty">{error}</p>}

        <div className="admin-stats four-cols">
          <div>
            <small>Utilisateurs totaux</small>
            <b>{stats?.users?.total_users ?? '—'}</b>
          </div>
          <div>
            <small>Professionnels en attente</small>
            <b>{stats ? totalPendingPros : '—'}</b>
          </div>
          <div>
            <small>Professionnels approuvés</small>
            <b>{stats ? totalApprovedPros : '—'}</b>
          </div>
          <div>
            <small>Note moyenne plateforme</small>
            <b>{avgRating}</b>
          </div>
        </div>

        <div className="desktop-two-col">
          <div className="admin-card">
            <h2>Demandes d’intervention & Activité</h2>
            <p>
              Suivi global des demandes, avis ({stats?.reviews?.total_reviews ?? 0}), conversations (
              {stats?.messaging?.total_conversations ?? 0}) et notifications non lues (
              {stats?.notifications?.unread_notifications ?? 0}).
            </p>
            <div className="admin-stats">
              <div>
                <small>Total demandes</small>
                <b>{stats?.service_requests?.total_requests ?? '—'}</b>
              </div>
              <div>
                <small>Actives</small>
                <b>{stats?.service_requests?.active_requests ?? '—'}</b>
              </div>
              <div>
                <small>Terminées</small>
                <b>{stats?.service_requests?.completed_requests ?? '—'}</b>
              </div>
            </div>
            <PrimaryButton onClick={() => go('admin-history')}>
              Demandes & Modération des avis
            </PrimaryButton>
            <PrimaryButton outline onClick={() => setAdminConfirm(true)} disabled={!stats}>
              Exporter le rapport (JSON)
            </PrimaryButton>
          </div>

          <div className="admin-card">
            <h2>Gestion rapide</h2>
            <button type="button" className="settings-row" onClick={() => go('admin-employees')}>
              <Users size={18} />
              <span>Professionnels & Utilisateurs ({stats?.users?.total_users ?? 0})</span>
              <ChevronRight size={17} />
            </button>
            <button type="button" className="settings-row" onClick={() => go('admin-search')}>
              <Search size={18} />
              <span>Recherche & Approbations ({totalPendingPros} en attente)</span>
              <ChevronRight size={17} />
            </button>
            <button type="button" className="settings-row" onClick={() => go('admin-performance')}>
              <UserRound size={18} />
              <span>Analytique d’activité</span>
              <ChevronRight size={17} />
            </button>
            <button type="button" className="settings-row" onClick={() => go('admin-services')}>
              <Wrench size={18} />
              <span>Catalogue des services</span>
              <ChevronRight size={17} />
            </button>
            <button type="button" className="settings-row" onClick={() => go('admin-profile')}>
              <Settings size={18} />
              <span>Profil administrateur</span>
              <ChevronRight size={17} />
            </button>
          </div>
        </div>

        {adminConfirm && (
          <div className="confirm-overlay" onClick={() => setAdminConfirm(false)}>
            <div className="admin-card" onClick={(e) => e.stopPropagation()}>
              <h2>Confirmer l’export</h2>
              <p>Télécharger les statistiques et l’activité actuelles au format JSON ?</p>
              <div className="admin-actions">
                <button type="button" className="btn btn-outline" onClick={() => setAdminConfirm(false)}>
                  Annuler
                </button>
                <button type="button" className="btn" onClick={handleExportJson}>
                  Exporter
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
