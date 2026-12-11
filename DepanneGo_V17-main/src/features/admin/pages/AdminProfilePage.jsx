import React from 'react';
import { LogOut } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import Field from '../../../components/forms/Field.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { DEFAULT_ADMIN_AVATAR } from '../../../services/api/mockData.js';

export default function AdminProfilePage() {
  const { adminProfile, setAdminProfile, logout } = useAuth();
  const { go } = useNavigation();
  const { notify } = useToast();

  return (
    <>
      <PageHeader title="Profil administrateur" backTarget="admin-dashboard" />
      <div className="page">
        <div className="auth-card">
          <div className="profile-top">
            <Avatar src={DEFAULT_ADMIN_AVATAR} initials="AD" large />
            <h2>{adminProfile.name}</h2>
            <span>Compte Administrateur Principal</span>
          </div>
          <Field
            label="NOM"
            value={adminProfile.name}
            onChange={(e) => setAdminProfile((p) => ({ ...p, name: e.target.value }))}
          />
          <Field
            label="ADRESSE EMAIL"
            value={adminProfile.email}
            onChange={(e) => setAdminProfile((p) => ({ ...p, email: e.target.value }))}
          />
          <Field
            label="TÉLÉPHONE"
            value={adminProfile.phone}
            onChange={(e) => setAdminProfile((p) => ({ ...p, phone: e.target.value }))}
          />
          <PrimaryButton onClick={() => notify('Profil administrateur enregistré')}>
            Enregistrer les informations
          </PrimaryButton>
          <PrimaryButton
            outline
            red
            onClick={() => {
              logout();
              go('login');
            }}
          >
            <LogOut size={17} /> Déconnexion
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
