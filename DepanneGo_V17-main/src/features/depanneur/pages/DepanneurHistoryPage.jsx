import React from 'react';
import { ClipboardList } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';

const HISTORY_ITEMS = [
  { title: 'Dépannage batterie · Renault Clio', date: '03/12/2026', amount: '1 500 DA' },
  { title: 'Diagnostic moteur · VW Tiguan', date: '01/12/2026', amount: '2 000 DA' },
  { title: 'Remorquage plateau · Peugeot 308', date: '28/11/2026', amount: '2 500 DA' }
];

export default function DepanneurHistoryPage() {
  return (
    <>
      <PageHeader title="Historique professionnel" backTarget="worker-home" />
      <div className="page">
        <h1>Interventions réalisées</h1>
        {HISTORY_ITEMS.map((h) => (
          <div className="history-item" key={h.title}>
            <div className="history-icon">
              <ClipboardList size={19} />
            </div>
            <div>
              <b>{h.title}</b>
              <small>{h.date} · Terminée</small>
            </div>
            <span>{h.amount}</span>
          </div>
        ))}
      </div>
    </>
  );
}
