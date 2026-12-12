import React from 'react';
import {
  Bell,
  ChevronRight,
  CircleHelp,
  ClipboardList,
  CreditCard,
  Heart,
  LogOut,
  ShieldCheck,
  UserRound
} from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';

const SETTINGS_ROWS = [
  ['Informations de compte', UserRound, 'profile-edit'],
  ['Mastercard •••• 1234', CreditCard, 'payments'],
  ['Notifications', Bell, 'notifications'],
  ['Confidentialité et sécurité', ShieldCheck, 'privacy'],
  ['Historique des interventions', ClipboardList, 'history'],
  ['Professionnels favoris', Heart, 'favorites'],
  ['Aide et assistance', CircleHelp, 'help']
];

export default function DriverProfilePage() {
  const { userProfile, userInitials, logout } = useAuth();
  const { historyList, favorites } = useAppData();
  const { go } = useNavigation();

  return (
    <>
      <PageHeader title="Mon profil" backTarget="home" />
      <div className="page">
        <div className="desktop-two-col">
          <div className="profile-card-box">
            <div className="profile-top">
              <Avatar src={userProfile.avatar} initials={userInitials} large />
              <h2>{userProfile.name}</h2>
              <span>{userProfile.email} · MEMBRE VÉRIFIÉ</span>
              <button type="button" className="edit-profile" onClick={() => go('profile-edit')}>
                Modifier le profil
              </button>
            </div>

            <div className="profile-stats">
              <div>
                <b>1 284</b>
                <small>Total des points</small>
              </div>
              <div>
                <b>{historyList.length}</b>
                <small>Interventions</small>
              </div>
              <div>
                <b>{favorites.length}</b>
                <small>Favoris</small>
              </div>
            </div>
          </div>

          <div>
            <h2 className="subheading">Méthode de paiement & Paramètres</h2>
            {SETTINGS_ROWS.map(([label, Icon, target]) => (
              <button type="button" className="settings-row" key={label} onClick={() => go(target)}>
                <Icon size={18} />
                <span>{label}</span>
                <ChevronRight size={17} />
              </button>
            ))}
            <button
              type="button"
              className="logout"
              onClick={async () => {
                await logout();
                go('login');
              }}
            >
              <LogOut size={17} /> Déconnecter
            </button>
          </div>
        </div>
      </div>
    </>
  );
}
