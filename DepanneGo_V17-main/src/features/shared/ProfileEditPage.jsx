import React from 'react';
import { PageHeader } from '../../app/layouts/AppLayout.jsx';
import Field from '../../components/forms/Field.jsx';
import PrimaryButton from '../../components/ui/PrimaryButton.jsx';
import { ROLES } from '../../constants/roles.js';
import { useAuth } from '../../context/AuthContext.jsx';
import { useNavigation } from '../../context/NavigationContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';

export default function ProfileEditPage() {
  const { role, userProfile, setUserProfile } = useAuth();
  const { go } = useNavigation();
  const { notify } = useToast();

  const backTarget = role === ROLES.DRIVER ? 'profile' : 'worker-profile';

  return (
    <>
      <PageHeader title="Informations de compte" backTarget={backTarget} />
      <div className="page">
        <div className="auth-card">
          <Field
            label="NOM COMPLET"
            placeholder="Nom"
            value={userProfile.name}
            onChange={(e) => setUserProfile((v) => ({ ...v, name: e.target.value }))}
          />
          <Field
            label="TÉLÉPHONE"
            placeholder="+213..."
            value={userProfile.phone}
            onChange={(e) => setUserProfile((v) => ({ ...v, phone: e.target.value }))}
          />
          <Field
            label="ADRESSE EMAIL"
            placeholder="Email"
            value={userProfile.email}
            onChange={(e) => setUserProfile((v) => ({ ...v, email: e.target.value }))}
          />
          <Field
            label="VÉHICULE PRINCIPAL"
            placeholder="Véhicule"
            value={userProfile.vehicle}
            onChange={(e) => setUserProfile((v) => ({ ...v, vehicle: e.target.value }))}
          />
          <PrimaryButton
            onClick={() => {
              notify('Informations mises à jour');
              go(backTarget);
            }}
          >
            Enregistrer les modifications
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
