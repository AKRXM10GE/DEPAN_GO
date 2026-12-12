import React, { useCallback, useEffect, useState } from 'react';
import { Bell, CheckCircle2, Trash2 } from 'lucide-react';
import { PageHeader } from '../../app/layouts/AppLayout.jsx';
import { getDefaultRouteForRole } from '../../app/routes/routeConfig.js';
import PrimaryButton from '../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../context/AppDataContext.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import { notificationService } from './services/notificationService.js';

export default function NotificationsPage() {
  const { role } = useAuth();
  const { refreshUnreadNotifications } = useAppData();
  const { notify } = useToast();

  const [notifications, setNotifications] = useState([]);
  const [page, setPage] = useState(1);
  const [pagination, setPagination] = useState({ next: null, previous: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadNotifications = useCallback(async () => {
    setError('');
    try {
      const data = await notificationService.listNotifications(page);
      setNotifications(data?.results || []);
      setPagination({ next: data?.next || null, previous: data?.previous || null });
    } catch (err) {
      setError(err?.message || 'Impossible de charger les notifications.');
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const handleMarkRead = async (item) => {
    if (item.is_read) return;
    try {
      const updated = await notificationService.markAsRead(item.id);
      setNotifications((prev) => prev.map((n) => (n.id === item.id ? updated : n)));
      await refreshUnreadNotifications();
    } catch {
      // ignore
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await notificationService.markAllAsRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      await refreshUnreadNotifications();
      notify('Toutes les notifications ont été marquées comme lues.');
    } catch (err) {
      notify(err?.message || 'Erreur lors de la mise à jour.');
    }
  };

  const handleDelete = async (e, id) => {
    e.stopPropagation();
    try {
      await notificationService.deleteNotification(id);
      setNotifications((prev) => prev.filter((n) => n.id !== id));
      await refreshUnreadNotifications();
    } catch (err) {
      notify(err?.message || 'Impossible de supprimer la notification.');
    }
  };

  return (
    <>
      <PageHeader title="Notifications" backTarget={getDefaultRouteForRole(role)} />
      <div className="page">
        <div className="section-heading">
          <h1>Notifications</h1>
          {notifications.some((n) => !n.is_read) && (
            <button type="button" className="text-link" onClick={handleMarkAllRead}>
              Tout marquer comme lu
            </button>
          )}
        </div>

        {loading && <p className="muted">Chargement des notifications...</p>}
        {error && <p className="empty">{error}</p>}
        {!loading && !error && notifications.length === 0 && (
          <p className="empty">Aucune notification pour le moment.</p>
        )}

        {notifications.map((n) => (
          <div
            className="notification"
            key={n.id}
            onClick={() => handleMarkRead(n)}
            style={{
              cursor: n.is_read ? 'default' : 'pointer',
              opacity: n.is_read ? 0.78 : 1
            }}
          >
            {n.is_read ? <CheckCircle2 size={20} /> : <Bell size={20} />}
            <div style={{ flex: 1 }}>
              <b>{n.title}</b>
              <p>{n.message}</p>
              <small>
                {n.created_at
                  ? new Date(n.created_at).toLocaleString('fr-FR', {
                      day: '2-digit',
                      month: 'short',
                      hour: '2-digit',
                      minute: '2-digit'
                    })
                  : ''}
                {!n.is_read ? ' · Non lue' : ''}
              </small>
            </div>
            <button
              type="button"
              className="round-action"
              onClick={(e) => handleDelete(e, n.id)}
              aria-label="Supprimer la notification"
            >
              <Trash2 size={15} />
            </button>
          </div>
        ))}

        {notifications.length > 0 && notifications.some((n) => !n.is_read) && (
          <PrimaryButton outline onClick={handleMarkAllRead}>
            Tout marquer comme lu
          </PrimaryButton>
        )}

        {(pagination.previous || pagination.next) && (
          <div className="admin-actions" style={{ marginTop: 14 }}>
            <button
              type="button"
              className="btn btn-outline"
              disabled={!pagination.previous}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Précédent
            </button>
            <button
              type="button"
              className="btn"
              disabled={!pagination.next}
              onClick={() => setPage((p) => p + 1)}
            >
              Suivant
            </button>
          </div>
        )}
      </div>
    </>
  );
}
