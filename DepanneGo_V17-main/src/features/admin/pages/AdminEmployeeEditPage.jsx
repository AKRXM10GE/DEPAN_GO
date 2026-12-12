import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';

export default function AdminEmployeeEditPage() {
  const { go } = useNavigation();

  return (
    <>
      <PageHeader title="Gestion du compte" backTarget="admin-employee-detail" />
      <div className="page">
        <div className="auth-card">
          <h1>Actions administratives</h1>
          <p className="muted">
            La réinitialisation de mot de passe par l’administrateur et la suppression définitive de
            compte ne sont pas implémentées côté backend. Utilisez l’écran de détails pour activer,
            désactiver, approuver, rejeter ou suspendre ce compte.
          </p>
          <PrimaryButton onClick={() => go('admin-employee-detail')}>
            Retour aux détails du compte
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
