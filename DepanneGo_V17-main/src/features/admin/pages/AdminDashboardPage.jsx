import React, { useState } from 'react';
import { ChevronRight, Search, Settings, UserRound, Users } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { adminService } from '../services/adminService.js';

export default function AdminDashboardPage() {
  const { employees, selectedEmployee } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();
  const [adminConfirm, setAdminConfirm] = useState(false);

  return (
    <>
      <PageHeader title="Tableau de bord Administrateur" />
      <div className="page">
        <div className="eyebrow">ESPACE ADMINISTRATEUR · SUPERVISION</div>
        <h1>Tableau de bord</h1>

        <div className="admin-stats four-cols">
          <div>
            <small>Total Employés</small>
            <b>{employees.length + 100}</b>
          </div>
          <div>
            <small>Disponible cette semaine</small>
            <b>37</b>
          </div>
          <div>
            <small>Heures totales</small>
            <b>140:15:00</b>
          </div>
          <div>
            <small>Restant / Attribué</small>
            <b>103:15:00</b>
          </div>
        </div>

        <div className="desktop-two-col">
          <div className="admin-card">
            <h2>Interventions de cette semaine</h2>
            <p>Suivi global des dépanneurs et mécaniciens actifs sur le réseau.</p>
            <div className="admin-stats">
              <div>
                <small>Total heures</small>
                <b>140:15</b>
              </div>
              <div>
                <small>Attribué</small>
                <b>103:15</b>
              </div>
              <div>
                <small>Restant</small>
                <b>46:45</b>
              </div>
            </div>
            <PrimaryButton onClick={() => go('admin-history')}>Interventions totales</PrimaryButton>
            <PrimaryButton outline onClick={() => setAdminConfirm(true)}>
              Exporter le rapport hebdomadaire
            </PrimaryButton>
          </div>

          <div className="admin-card">
            <h2>Gestion rapide des équipes</h2>
            <button type="button" className="settings-row" onClick={() => go('admin-employees')}>
              <Users size={18} />
              <span>Tous les employés ({employees.length})</span>
              <ChevronRight size={17} />
            </button>
            <button type="button" className="settings-row" onClick={() => go('admin-search')}>
              <Search size={18} />
              <span>Recherche d’employés</span>
              <ChevronRight size={17} />
            </button>
            <button type="button" className="settings-row" onClick={() => go('admin-employee-detail')}>
              <UserRound size={18} />
              <span>Détails de l’employé ({selectedEmployee.name})</span>
              <ChevronRight size={17} />
            </button>
            <button type="button" className="settings-row" onClick={() => go('admin-profile')}>
              <Settings size={18} />
              <span>Informations du profil administrateur</span>
              <ChevronRight size={17} />
            </button>
          </div>
        </div>

        {adminConfirm && (
          <div className="confirm-overlay" onClick={() => setAdminConfirm(false)}>
            <div className="admin-card" onClick={(e) => e.stopPropagation()}>
              <h2>Confirmer</h2>
              <p>Pour exporter le tableau de bord hebdomadaire, cliquez sur Exporter.</p>
              <div className="admin-actions">
                <button type="button" className="btn btn-outline" onClick={() => setAdminConfirm(false)}>
                  Annuler
                </button>
                <button
                  type="button"
                  className="btn"
                  onClick={async () => {
                    await adminService.exportWeeklyReport();
                    setAdminConfirm(false);
                    notify('Rapport hebdomadaire exporté avec succès !');
                  }}
                >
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
