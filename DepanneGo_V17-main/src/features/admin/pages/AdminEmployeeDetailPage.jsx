import React, { useState } from 'react';
import { Lock, Unlock } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';

export default function AdminEmployeeDetailPage() {
  const { selectedEmployee } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();
  const [weekLocked, setWeekLocked] = useState(false);

  return (
    <>
      <PageHeader title="Détails de l’employé" backTarget="admin-employees" />
      <div className="page">
        <div className="desktop-two-col">
          <div className="admin-card">
            <div className="profile-top">
              <Avatar src={selectedEmployee.photo} initials={selectedEmployee.initials} large />
              <h2>{selectedEmployee.name}</h2>
              <span>
                {selectedEmployee.role} · {selectedEmployee.email}
              </span>
            </div>

            <div className="admin-stats">
              <div>
                <small>Soumises</small>
                <b>{selectedEmployee.weeklyHours}</b>
              </div>
              <div>
                <small>Attribuées</small>
                <b>{selectedEmployee.annualHours}</b>
              </div>
              <div>
                <small>Statut</small>
                <b>{selectedEmployee.status}</b>
              </div>
            </div>

            <div className="admin-actions">
              <PrimaryButton outline onClick={() => go('admin-performance')}>
                Vue hebdomadaire
              </PrimaryButton>
              <PrimaryButton onClick={() => go('admin-employee-edit')}>Modifier le profil</PrimaryButton>
            </div>
          </div>

          <div>
            <h2 className="subheading">Horaires & Services de la semaine</h2>
            {selectedEmployee.schedule.map((slot) => (
              <div className="admin-card" key={slot.day}>
                <div className="row-between">
                  <b>{slot.day}</b>
                  <span className="green-text">Soumises : {slot.service}</span>
                </div>
                <div className="row-between">
                  <small>{slot.start}</small>
                  <small>──────────────</small>
                  <small>{slot.end}</small>
                </div>
              </div>
            ))}
            <PrimaryButton
              onClick={() => {
                setWeekLocked((v) => !v);
                notify(weekLocked ? 'Semaine déverrouillée' : 'Cette semaine a été verrouillée');
              }}
            >
              {weekLocked ? <Unlock size={16} /> : <Lock size={16} />}{' '}
              {weekLocked ? 'Semaine verrouillée (Déverrouiller)' : 'Verrouiller cette semaine'}
            </PrimaryButton>
          </div>
        </div>
      </div>
    </>
  );
}
