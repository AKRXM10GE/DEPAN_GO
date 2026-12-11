import React from 'react';
import { CalendarDays, CheckCircle2, ChevronRight, ClipboardList, UserRound } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Photo from '../../../components/common/Photo.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import { SCENES } from '../../../constants/photos.js';
import { ROLES } from '../../../constants/roles.js';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useDepanneurWorkspace } from '../hooks/useDepanneurWorkspace.js';

export default function DepanneurHomePage() {
  const { go } = useNavigation();
  const { workerRequests, workerOnline, mapPoints, toggleOnline } = useDepanneurWorkspace();

  return (
    <>
      <PageHeader title={`Section ${ROLES.DEPANNEUR}`} />
      <div className="page home-page">
        <div className="worker-hero">
          <Photo className="worker-hero-photo" src={SCENES.towOperator} />
          <div className="worker-hero-copy">
            <div className="eyebrow">ESPACE PROFESSIONNEL · {ROLES.DEPANNEUR.toUpperCase()}</div>
            <h1>Tableau de bord {ROLES.DEPANNEUR}</h1>
            <p className="muted">Gérez vos demandes d'intervention en temps réel et votre disponibilité.</p>
          </div>
        </div>

        <div className="admin-stats">
          <div>
            <small>Demandes reçues</small>
            <b>{workerRequests.length}</b>
          </div>
          <div>
            <small>Acceptées</small>
            <b>{workerRequests.filter((r) => r.status === 'accepted').length + 8}</b>
          </div>
          <div>
            <small>Statut GPS</small>
            <b>{workerOnline ? 'En ligne' : 'Hors ligne'}</b>
          </div>
        </div>

        <div>
          <h2 className="subheading">Actions rapides</h2>
          <button type="button" className="settings-row" onClick={() => go('worker-requests')}>
            <ClipboardList size={18} />
            <span>Demandes d'assistance reçues ({workerRequests.length})</span>
            <ChevronRight size={17} />
          </button>
          <button type="button" className="settings-row" onClick={() => go('worker-history')}>
            <CalendarDays size={18} />
            <span>Historique des interventions</span>
            <ChevronRight size={17} />
          </button>
          <button type="button" className="settings-row" onClick={() => go('worker-profile')}>
            <UserRound size={18} />
            <span>Mon profil {ROLES.DEPANNEUR}</span>
            <ChevronRight size={17} />
          </button>
          <button type="button" className="settings-row" onClick={toggleOnline}>
            <CheckCircle2 size={18} />
            <span>Disponibilité : {workerOnline ? 'En ligne' : 'Hors ligne'}</span>
            <span className="green-text">Basculer</span>
          </button>
        </div>

        <div className="worker-map-below">
          <h2 className="subheading">Ma position & clients à proximité</h2>
          <p className="muted worker-map-legend">
            <span className="legend-dot legend-self" /> Vous ({ROLES.DEPANNEUR})
            <span className="legend-dot legend-client" /> Clients en attente (
            {workerRequests.filter((r) => r.status !== 'refused').length})
          </p>
          <InteractiveMap tall hideUser live={false} providers={mapPoints} />
        </div>
      </div>
    </>
  );
}
