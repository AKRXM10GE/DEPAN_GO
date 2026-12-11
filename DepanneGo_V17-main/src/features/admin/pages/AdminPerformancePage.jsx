import React from 'react';
import { Share2 } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';

const WEEKLY_ROWS = [
  { label: 'Cette semaine', sub: '40 hrs', attr: '28 hrs', rest: '12 hrs' },
  { label: 'Semaine 41 (Sep 20-26)', sub: '40 hrs', attr: '40 hrs', rest: '0 hrs' },
  { label: 'Semaine 40 (Sep 13-19)', sub: '40 hrs', attr: '40 hrs', rest: '0 hrs' },
  { label: 'Semaine 39 (Sep 6-12)', sub: '50 hrs', attr: '40 hrs', rest: '10 hrs' }
];

export default function AdminPerformancePage() {
  const { selectedEmployee } = useAppData();
  const { notify } = useToast();

  return (
    <>
      <PageHeader title="Employee Details" backTarget="admin-employee-detail" />
      <div className="page">
        <h1>{selectedEmployee.name} — Suivi des semaines</h1>
        <div className="cards-grid-responsive">
          {WEEKLY_ROWS.map((w) => (
            <div className="admin-card" key={w.label}>
              <b>{w.label}</b>
              <div className="admin-stats">
                <div>
                  <small>Soumises</small>
                  <b>{w.sub}</b>
                </div>
                <div>
                  <small>Attribuées</small>
                  <b>{w.attr}</b>
                </div>
                <div>
                  <small>Restant</small>
                  <b>{w.rest}</b>
                </div>
              </div>
            </div>
          ))}
        </div>
        <PrimaryButton outline onClick={() => notify('Planning partagé avec l’employé')}>
          <Share2 size={16} /> Partager avec l’employé
        </PrimaryButton>
      </div>
    </>
  );
}
