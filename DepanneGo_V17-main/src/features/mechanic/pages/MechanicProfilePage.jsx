import React from 'react';
import { LogOut, Star } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import { ROLES } from '../../../constants/roles.js';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useMechanicWorkspace } from '../hooks/useMechanicWorkspace.js';

export default function MechanicProfilePage() {
  const { userProfile, logout } = useAuth();
  const { go } = useNavigation();
  const { profile, selfProvider, historyList, reviews, approvalLabel } = useMechanicWorkspace();

  const ratingValue =
    profile?.rating_average != null ? Number(profile.rating_average).toFixed(1) : '0.0';
  const completedCount = historyList.filter((h) => h.status === 'COMPLETED').length;
  const totalReviews = profile?.total_reviews ?? reviews.length ?? 0;

  return (
    <>
      <PageHeader title="Profil professionnel" backTarget="worker-home" />
      <div className="page">
        <div className="auth-card">
          <div className="profile-top">
            <Avatar src={selfProvider.photo} initials={selfProvider.initials} large />
            <h2>{profile?.business_name || userProfile.name || ROLES.MECHANIC}</h2>
            <span>
              {ROLES.MECHANIC} · {approvalLabel}
            </span>
            {profile?.specialty && <small className="muted">{profile.specialty}</small>}
            {profile?.commune && (
              <small className="muted">
                {profile.commune}
                {profile.city ? `, ${profile.city}` : ''}
              </small>
            )}
            <button type="button" className="edit-profile" onClick={() => go('profile-edit')}>
              Modifier le profil
            </button>
          </div>
          <div className="profile-stats">
            <div>
              <b>{ratingValue}</b>
              <small>Note</small>
            </div>
            <div>
              <b>{completedCount}</b>
              <small>Terminées</small>
            </div>
            <div>
              <b>{totalReviews}</b>
              <small>Avis</small>
            </div>
          </div>

          {reviews.length > 0 && (
            <div style={{ marginBottom: 16 }}>
              <h2 className="subheading">Derniers avis</h2>
              {reviews.slice(0, 3).map((rev) => (
                <div className="history-item" key={rev.id}>
                  <div className="history-icon">
                    <Star size={16} />
                  </div>
                  <div>
                    <b>
                      {rev.driver_name || 'Conducteur'} · {rev.rating}/5
                    </b>
                    <small>{rev.comment || 'Aucun commentaire'}</small>
                  </div>
                </div>
              ))}
            </div>
          )}

          <button
            type="button"
            className="logout"
            onClick={async () => {
              await logout();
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
