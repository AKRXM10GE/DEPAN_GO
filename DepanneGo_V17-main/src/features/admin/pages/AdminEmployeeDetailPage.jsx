import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, ShieldAlert, XCircle } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { getInitials } from '../../../utils/formatters.js';
import { adminService } from '../services/adminService.js';

function parseTarget(rawId) {
  if (typeof rawId === 'string' && rawId.includes(':')) {
    const [kind, id] = rawId.split(':');
    return { kind, id };
  }
  return { kind: null, id: null };
}

export default function AdminEmployeeDetailPage() {
  const { selectedEmployeeId } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  const { kind, id } = parseTarget(selectedEmployeeId);
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionBusy, setActionBusy] = useState(false);
  const [reason, setReason] = useState('');

  const loadDetail = useCallback(async () => {
    if (!id) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res =
        kind === 'professionals'
          ? await adminService.getProfessionalDetail(id)
          : await adminService.getUserDetail(id);
      setDetail(res);
    } catch (err) {
      setError(err?.message || 'Impossible de charger les détails.');
    } finally {
      setLoading(false);
    }
  }, [kind, id]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  const handleProAction = async (action) => {
    if (!detail?.id) return;
    setActionBusy(true);
    try {
      if (action === 'approve') {
        await adminService.approveProfessional(detail.id, reason);
        notify('Professionnel approuvé.');
      } else if (action === 'reject') {
        await adminService.rejectProfessional(detail.id, reason);
        notify('Professionnel rejeté.');
      } else if (action === 'suspend') {
        await adminService.suspendProfessional(detail.id, reason);
        notify('Professionnel suspendu.');
      }
      await loadDetail();
    } catch (err) {
      notify(err?.message || 'Action impossible.');
    } finally {
      setActionBusy(false);
    }
  };

  const handleToggleUserActive = async () => {
    const targetUserId = kind === 'professionals' ? detail?.user_id : detail?.id;
    if (!targetUserId) return;
    setActionBusy(true);
    try {
      await adminService.updateUserStatus(targetUserId, !detail.is_active, reason);
      notify(detail.is_active ? 'Compte désactivé.' : 'Compte réactivé.');
      await loadDetail();
    } catch (err) {
      notify(err?.message || 'Impossible de modifier le statut du compte.');
    } finally {
      setActionBusy(false);
    }
  };

  const displayName =
    detail?.business_name || detail?.full_name || detail?.email || 'Détails';

  return (
    <>
      <PageHeader title="Détails du compte" backTarget="admin-employees" />
      <div className="page">
        {!id && <p className="empty">Sélectionnez un utilisateur ou professionnel depuis la liste.</p>}
        {loading && <p className="muted">Chargement des détails...</p>}
        {error && <p className="empty">{error}</p>}

        {detail && (
          <div className="desktop-two-col">
            <div className="admin-card">
              <div className="profile-top">
                <Avatar src={detail.avatar || null} initials={getInitials(displayName)} large />
                <h2>{displayName}</h2>
                <span>
                  {detail.provider_type || detail.role} · {detail.email}
                </span>
                <small className="muted">{detail.phone || 'Téléphone non renseigné'}</small>
              </div>

              <div className="admin-stats">
                <div>
                  <small>Compte</small>
                  <b>{detail.is_active ? 'Actif' : 'Inactif'}</b>
                </div>
                <div>
                  <small>{kind === 'professionals' ? 'Approbation' : 'Rôle'}</small>
                  <b>{kind === 'professionals' ? detail.approval_status : detail.role}</b>
                </div>
                <div>
                  <small>{kind === 'professionals' ? 'Note' : 'Commune'}</small>
                  <b>
                    {kind === 'professionals'
                      ? `${Number(detail.rating_average || 0).toFixed(1)} (${detail.total_reviews || 0})`
                      : detail.profile?.commune || '—'}
                  </b>
                </div>
              </div>

              <label className="field" style={{ marginTop: 12 }}>
                <span>MOTIF ADMINISTRATIF (OPTIONNEL)</span>
                <input
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="Ex: Dossier vérifié / Document manquant..."
                />
              </label>

              <div className="admin-actions" style={{ marginTop: 10 }}>
                <PrimaryButton outline onClick={handleToggleUserActive} disabled={actionBusy}>
                  {detail.is_active ? 'Désactiver le compte' : 'Réactiver le compte'}
                </PrimaryButton>
                <PrimaryButton onClick={() => go('admin-employees')}>Retour à la liste</PrimaryButton>
              </div>
            </div>

            {kind === 'professionals' && (
              <div className="admin-card">
                <h2 className="subheading">Validation professionnelle</h2>
                <p className="muted">
                  Ville / Commune : {detail.commune || '—'}, {detail.city || '—'}
                  <br />
                  Tarif de base : {detail.base_price ?? '—'} DZD · En ligne :{' '}
                  {detail.is_online ? 'Oui' : 'Non'}
                </p>

                <div className="action-buttons-stack" style={{ marginTop: 16 }}>
                  <PrimaryButton
                    disabled={actionBusy || !detail.is_active}
                    onClick={() => handleProAction('approve')}
                  >
                    <CheckCircle2 size={17} /> Approuver le professionnel
                  </PrimaryButton>
                  <PrimaryButton
                    outline
                    disabled={actionBusy}
                    onClick={() => handleProAction('reject')}
                  >
                    <XCircle size={17} /> Rejeter
                  </PrimaryButton>
                  <PrimaryButton
                    outline
                    red
                    disabled={actionBusy}
                    onClick={() => handleProAction('suspend')}
                  >
                    <ShieldAlert size={17} /> Suspendre
                  </PrimaryButton>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}
