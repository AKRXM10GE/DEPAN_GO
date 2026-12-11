import React from 'react';
import { KeyRound, Trash2 } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import Field from '../../../components/forms/Field.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { adminService } from '../services/adminService.js';

export default function AdminEmployeeEditPage() {
  const { employees, setEmployees, selectedEmployee, setSelectedEmployeeId, setCustomPros } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  return (
    <>
      <PageHeader title={selectedEmployee.name} backTarget="admin-employee-detail" />
      <div className="page">
        <div className="auth-card">
          <div className="profile-top">
            <Avatar src={selectedEmployee.photo} initials={selectedEmployee.initials} xl />
            <h2>{selectedEmployee.name}</h2>
            <span>{selectedEmployee.role}</span>
          </div>

          <Field
            label="NOM"
            value={selectedEmployee.name}
            onChange={(e) =>
              setEmployees((list) =>
                list.map((emp) => (emp.id === selectedEmployee.id ? { ...emp, name: e.target.value } : emp))
              )
            }
          />
          <Field
            label="ADRESSE EMAIL"
            value={selectedEmployee.email}
            onChange={(e) =>
              setEmployees((list) =>
                list.map((emp) => (emp.id === selectedEmployee.id ? { ...emp, email: e.target.value } : emp))
              )
            }
          />

          <div className="admin-actions">
            <PrimaryButton
              outline
              onClick={async () => {
                await adminService.resetEmployeePassword(selectedEmployee.email);
                notify(`Lien de réinitialisation envoyé à ${selectedEmployee.email}`);
              }}
            >
              <KeyRound size={16} /> Réinitialiser le mot de passe
            </PrimaryButton>
            <PrimaryButton
              outline
              red
              onClick={() => {
                if (employees.length <= 1) {
                  notify('Impossible de supprimer le dernier employé.');
                  return;
                }
                const remaining = employees.filter((e) => e.id !== selectedEmployee.id);
                setEmployees(remaining);
                if (selectedEmployee.providerId) {
                  setCustomPros((list) => list.filter((p) => p.id !== selectedEmployee.providerId));
                }
                setSelectedEmployeeId(remaining[0].id);
                notify('Compte employé supprimé');
                go('admin-employees');
              }}
            >
              <Trash2 size={16} /> Supprimer le compte
            </PrimaryButton>
          </div>
        </div>
      </div>
    </>
  );
}
