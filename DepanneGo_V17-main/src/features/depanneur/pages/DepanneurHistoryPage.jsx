import React from 'react';
import { ClipboardList } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { useDepanneurWorkspace } from '../hooks/useDepanneurWorkspace.js';

export default function DepanneurHistoryPage() {
  const { historyList, loading, error } = useDepanneurWorkspace();

  return (
    <>
      <PageHeader title="Historique professionnel" backTarget="worker-home" />
      <div className="page">
        <h1>Interventions réalisées</h1>
        {loading && <p className="muted">Chargement de l'historique...</p>}
        {error && <p className="empty">{error}</p>}
        {!loading && !error && historyList.length === 0 && (
          <p className="empty">Aucune intervention terminée ou archivée pour le moment.</p>
        )}
        {historyList.map((h) => (
          <div className="history-item" key={h.id}>
            <div className="history-icon">
              <ClipboardList size={19} />
            </div>
            <div>
              <b>
                {h.referenceCode} · {h.vehicle}
              </b>
              <small>
                {h.time || '—'} · {h.statusLabel}
              </small>
            </div>
            <span>{h.price}</span>
          </div>
        ))}
      </div>
    </>
  );
}
