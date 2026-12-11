import React from 'react';
import { LogOut } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import { ROLES } from '../../../constants/roles.js';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useMechanicWorkspace } from '../hooks/useMechanicWorkspace.js';

export default function MechanicProfilePage() {
  const { userProfile, logout } = useAuth();
  const { go } = useNavigation();
  const { selfProvider } = useMechanicWorkspace();

  return (
    <>
      <PageHeader title="Profil professionnel" backTarget="worker-home" />
      <div className="page">
        <div className="auth-card">
          <div className="profile-top">
            <Avatar src={selfProvider.photo} initials="RD" large />
            <h2>
              {userProfile.name !== 'Utilisateur Dépanne Go' ? userProfile.name : 'Rafik Diagnostic'}
            </h2>
            <span>{ROLES.MECHANIC} · Professionnel vérifié</span>
            <button type="button" className="edit-profile" onClick={() => go('profile-edit')}>
              Modifier le profil
            </button>
          </div>
          <div className="profile-stats">
            <div>
              <b>4.9</b>
              <small>Note</small>
            </div>
            <div>
              <b>148</b>
              <small>Interventions</small>
            </div>
            <div>
              <b>98%</b>
              <small>Réussite</small>
            </div>
          </div>
          <button
            type="button"
            className="logout"
            onClick={() => {
              logout();
              go('login');
            }}
          >
            <LogOut size={17} /> Déconnexion
          </button>
        </div>
      </div>
    </>
  );
}
