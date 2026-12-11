import React from 'react';
import { ClipboardList } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';

export default function AdminHistoryPage() {
  const { historyList } = useAppData();

  return (
    <>
      <PageHeader title="Historique des interventions" backTarget="admin-dashboard" />
      <div className="page">
        <h1>Historique global des interventions</h1>
        {historyList.map((h) => (
          <div className="history-item" key={h.id}>
            <div className="history-icon">
              <ClipboardList size={19} />
            </div>
            <div>
              <b>{h.title}</b>
              <small>
                #{h.id} · {h.date} · {h.status}
              </small>
            </div>
            <span>{h.price}</span>
          </div>
        ))}
      </div>
    </>
  );
}
