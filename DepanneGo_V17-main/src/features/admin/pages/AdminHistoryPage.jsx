import React, { useCallback, useEffect, useState } from 'react';
import { ClipboardList, Star, Trash2 } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { adminService } from '../services/adminService.js';

export default function AdminHistoryPage() {
  const { notify } = useToast();

  const [tab, setTab] = useState('requests'); // 'requests' | 'reviews'
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ count: 0, next: null, previous: null, results: [] });
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [reviewToDelete, setReviewToDelete] = useState(null);
  const [moderationReason, setModerationReason] = useState('');
  const [deleting, setDeleting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'requests') {
        const res = await adminService.listRequests({ status: statusFilter, page });
        setData(res);
      } else {
        const res = await adminService.listReviews({ page });
        setData(res);
      }
    } catch (err) {
      setError(err?.message || 'Erreur lors du chargement.');
    } finally {
      setLoading(false);
    }
  }, [tab, statusFilter, page]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleOpenRequest = async (id) => {
    try {
      const detail = await adminService.getRequestDetail(id);
      setSelectedRequest(detail);
    } catch (err) {
      notify(err?.message || 'Impossible de charger les détails.');
    }
  };

  const handleConfirmDeleteReview = async () => {
    if (!reviewToDelete) return;
    if (!moderationReason.trim()) {
      notify('Veuillez saisir un motif de modération.');
      return;
    }
    setDeleting(true);
    try {
      await adminService.deleteReview(reviewToDelete.id, moderationReason.trim());
      notify('Avis supprimé et note du prestataire recalculée.');
      setReviewToDelete(null);
      setModerationReason('');
      await loadData();
    } catch (err) {
      notify(err?.message || "Impossible de supprimer l'avis.");
    } finally {
      setDeleting(false);
    }
  };

  const items = data?.results || [];

  return (
    <>
      <PageHeader title="Demandes & Avis" backTarget="admin-dashboard" />
      <div className="page">
        <h1>{tab === 'requests' ? 'Suivi des demandes' : 'Modération des avis'}</h1>

        <div className="role-pills" style={{ marginBottom: 14 }}>
          <button
            type="button"
            className={tab === 'requests' ? 'selected' : ''}
            onClick={() => {
              setTab('requests');
              setPage(1);
            }}
          >
            Demandes d’intervention
          </button>
          <button
            type="button"
            className={tab === 'reviews' ? 'selected' : ''}
            onClick={() => {
              setTab('reviews');
              setPage(1);
            }}
          >
            Avis & Notes
          </button>
        </div>

        {tab === 'requests' && (
          <div style={{ marginBottom: 14 }}>
            <select
              className="field-select"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="ALL">Tous les statuts</option>
              <option value="PENDING">PENDING</option>
              <option value="ACCEPTED">ACCEPTED</option>
              <option value="EN_ROUTE">EN_ROUTE</option>
              <option value="COMPLETED">COMPLETED</option>
              <option value="REFUSED">REFUSED</option>
              <option value="CANCELLED">CANCELLED</option>
            </select>
          </div>
        )}

        {loading && <p className="muted">Chargement...</p>}
        {error && <p className="empty">{error}</p>}
        {!loading && !error && items.length === 0 && (
          <p className="empty">Aucun élément trouvé.</p>
        )}

        {tab === 'requests' &&
          items.map((r) => (
            <div
              className="history-item"
              key={r.id}
              onClick={() => handleOpenRequest(r.id)}
              style={{ cursor: 'pointer' }}
            >
              <div className="history-icon">
                <ClipboardList size={19} />
              </div>
              <div>
                <b>
                  {r.reference_code} · {r.problem_type} · {r.provider_name}
                </b>
                <small>
                  {r.driver_email} · {r.status} · {r.request_mode}
                </small>
              </div>
              <span>{r.price_dzd ? `${Math.round(Number(r.price_dzd))} DA` : '—'}</span>
            </div>
          ))}

        {tab === 'reviews' &&
          items.map((rev) => (
            <div className="history-item" key={rev.id}>
              <div className="history-icon">
                <Star size={19} />
              </div>
              <div style={{ flex: 1 }}>
                <b>
                  {rev.reference_code} · {rev.rating}/5 ({rev.provider_type})
                </b>
                <small>
                  {rev.driver_email} — {rev.comment || 'Aucun commentaire'}
                </small>
              </div>
              <button
                type="button"
                className="round-action"
                onClick={() => setReviewToDelete(rev)}
                aria-label="Modérer l'avis"
              >
                <Trash2 size={16} />
              </button>
            </div>
          ))}

        {(data?.previous || data?.next) && (
          <div className="admin-actions" style={{ marginTop: 16 }}>
            <button
              type="button"
              className="btn btn-outline"
              disabled={!data?.previous}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Précédent
            </button>
            <button
              type="button"
              className="btn"
              disabled={!data?.next}
              onClick={() => setPage((p) => p + 1)}
            >
              Suivant
            </button>
          </div>
        )}

        {selectedRequest && (
          <div className="confirm-overlay" onClick={() => setSelectedRequest(null)}>
            <div className="admin-card" onClick={(e) => e.stopPropagation()}>
              <h2>{selectedRequest.reference_code}</h2>
              <p className="muted">
                Conducteur : {selectedRequest.driver_name} ({selectedRequest.driver_email})
                <br />
                Prestataire : {selectedRequest.provider_name} ({selectedRequest.provider_type})
                <br />
                Statut : {selectedRequest.status} · Tarif : {selectedRequest.price_dzd} DZD
              </p>
              {selectedRequest.tracking_timeline?.length > 0 && (
                <div style={{ marginTop: 8 }}>
                  <small>CHRONOLOGIE</small>
                  {selectedRequest.tracking_timeline.map((ev) => (
                    <div key={ev.id} style={{ fontSize: 13, marginTop: 4 }}>
                      {ev.step_index + 1}. {ev.step_label}
                    </div>
                  ))}
                </div>
              )}
              <div className="admin-actions" style={{ marginTop: 12 }}>
                <button type="button" className="btn" onClick={() => setSelectedRequest(null)}>
                  Fermer
                </button>
              </div>
            </div>
          </div>
        )}

        {reviewToDelete && (
          <div className="confirm-overlay" onClick={() => setReviewToDelete(null)}>
            <div className="admin-card" onClick={(e) => e.stopPropagation()}>
              <h2>Supprimer cet avis ?</h2>
              <p className="muted">Demande {reviewToDelete.reference_code}</p>
              <label className="field">
                <span>MOTIF DE MODÉRATION (OBLIGATOIRE)</span>
                <input
                  value={moderationReason}
                  onChange={(e) => setModerationReason(e.target.value)}
                  placeholder="Ex: Contenu inapproprié / spam"
                />
              </label>
              <div className="admin-actions" style={{ marginTop: 12 }}>
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={() => setReviewToDelete(null)}
                >
                  Annuler
                </button>
                <button
                  type="button"
                  className="btn btn-red"
                  disabled={deleting}
                  onClick={handleConfirmDeleteReview}
                >
                  {deleting ? 'Suppression...' : 'Supprimer'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
