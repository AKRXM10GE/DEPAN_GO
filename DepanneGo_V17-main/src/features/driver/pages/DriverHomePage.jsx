import React from 'react';
import { Truck, Wrench } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import Photo from '../../../components/common/Photo.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import LocationPicker from '../../../components/maps/LocationPicker.jsx';
import { SCENES } from '../../../constants/photos.js';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import ServiceSearchDropdown from '../components/ServiceSearchDropdown.jsx';

export default function DriverHomePage() {
  const { userProfile, firstName, userInitials } = useAuth();
  const { driverLocation, setDriverLocation, driverCenter, driverLabel } = useAppData();
  const { go } = useNavigation();

  return (
    <>
      <PageHeader title="Accueil" />
      <div className="page home-page">
        <div className="home-greeting">
          <div>
            <span className="eyebrow">SYSTÈME ONLINE · SUIVI EN DIRECT ACTIF</span>
            <h1>
              Salut, {firstName} <span>✦</span>
            </h1>
            <p className="muted">Quel service voulez-vous aujourd’hui ?</p>
          </div>
          <button type="button" className="avatar-btn" onClick={() => go('profile')}>
            <Avatar src={userProfile.avatar} initials={userInitials} />
          </button>
        </div>

        <ServiceSearchDropdown />

        <div className="home-middle-services">
          <div className="section-heading center-heading">
            <h2>Services</h2>
          </div>
          <div className="service-grid service-grid-centered home-services-green">
            <button type="button" className="service-card-green" onClick={() => go('providers')}>
              <Photo className="service-photo" src={SCENES.towTruck} />
              <span className="service-icon">
                <Truck size={22} />
              </span>
              <b className="service-title-green">DÉPANNEUR</b>
              <small>Remorquage & dépannage rapide</small>
            </button>
            <button type="button" className="service-card-green" onClick={() => go('mechanics')}>
              <Photo className="service-photo" src={SCENES.mechanic} />
              <span className="service-icon">
                <Wrench size={22} />
              </span>
              <b className="service-title-green">MÉCANICIEN</b>
              <small>Diagnostic & réparation sur place</small>
            </button>
          </div>
        </div>

        <div className="home-bottom-map">
          <div className="section-heading">
            <h2>Carte GPS en temps réel</h2>
            <button type="button" className="text-link" onClick={() => go('gps-map-only')}>
              Plein écran
            </button>
          </div>
          <LocationPicker value={driverLocation} onChange={setDriverLocation} />
          <InteractiveMap userOnly customCenter={driverCenter} customLabel={driverLabel} />
        </div>
      </div>
    </>
  );
}
