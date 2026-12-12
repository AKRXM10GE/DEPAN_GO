import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';

export default function AdminEmployeeAddPage() {
  const { go } = useNavigation();

  return (
    <>
      <PageHeader title="Nouveau professionnel" backTarget="admin-employees" />
      <div className="page">
        <div className="auth-card">
          <div className="eyebrow">INSCRIPTION & APPROBATION</div>
          <h1>Ajout de professionnel</h1>
          <p className="muted">
            La création directe d’un compte professionnel depuis le panneau administrateur n’est
            pas implémentée côté backend. Les dépanneurs et mécaniciens s’inscrivent via
            l’écran d’inscription (/api/v1/auth/register/), puis apparaissent automatiquement en
            statut <b>PENDING</b> dans la liste des approbations.
          </p>
          <PrimaryButton onClick={() => go('admin-search')}>
            Voir les approbations en attente
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
