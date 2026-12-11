import React from 'react';
import { AlertCircle, ArrowRight, Heart, MessageCircle, Phone, Star } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import Photo from '../../../components/common/Photo.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { SCENES } from '../../../constants/photos.js';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { useDriverProviders } from '../hooks/useDriverProviders.js';

export default function ProviderDetailPage() {
  const { userProfile, userInitials } = useAuth();
  const {
    selectedProvider,
    favorites,
    toggleFavorite,
    driverCenter,
    driverLabel,
    setActiveRequestId,
    setLiveCountdownSec,
    setHistoryList,
    setWorkerRequests
  } = useAppData();
  const { mechanicAllowsRequest } = useDriverProviders();
  const { go } = useNavigation();
  const { notify } = useToast();

  const isDepanneur = selectedProvider.type === 'depanneur';
  const backRoute = isDepanneur ? 'providers' : 'mechanics';

  const handleDepanneurDirectIntervention = () => {
    const newId = `DG-0${Math.floor(143 + Math.random() * 800)}`;
    setActiveRequestId(`#${newId}`);
    setLiveCountdownSec(342);

    const newHist = {
      id: newId,
      title: `Dépannage & Remorquage · ${selectedProvider.name}`,
      date: '03 décembre 2026',
      status: 'En cours',
      price: selectedProvider.price
    };
    setHistoryList((prev) => [newHist, ...prev]);

    setWorkerRequests((prev) => [
      {
        id: newId,
        clientName: userProfile.name,
        avatar: userProfile.avatar,
        initials: userInitials,
        vehicle: userProfile.vehicle,
        issue: 'Demande de dépannage immédiat (Live Tracking)',
        location: driverLabel || 'Alger Centre (position par défaut)',
        coords: driverCenter || [36.7538, 3.0588],
        price: selectedProvider.price,
        status: 'accepted',
        time: 'À l’instant'
      },
      ...prev
    ]);

    go('depanneur-live-tracking');
    notify(`Suivi en direct activé avec ${selectedProvider.name}`);
  };

  return (
    <>
      <PageHeader title="Profil du professionnel" backTarget={backRoute} />
      <div className="page">
        <div className="eyebrow">NEON NAVIGATOR · PREMIUM ROADSIDE HUD</div>

        <div className="desktop-two-col">
          <div>
            <div className="provider-hero-card">
              <Photo
                className="provider-cover"
                src={selectedProvider.type === 'depanneur' ? SCENES.towTruck : SCENES.workshop}
              />
              <div className="provider-profile">
                <Avatar src={selectedProvider.photo} initials={selectedProvider.initials} large />
                <div>
                  <h2>{selectedProvider.name}</h2>
                  <p>{selectedProvider.job}</p>
                  <span className="license-tag">{selectedProvider.license}</span>
                  <span className="rating">
                    <Star size={13} fill="currentColor" /> {selectedProvider.rating} ({selectedProvider.reviewsCount} avis) · Vérifié
                  </span>
                </div>
                <button
                  type="button"
                  className="heart-btn"
                  onClick={() => toggleFavorite(selectedProvider.id)}
                  aria-label="Ajouter aux favoris"
                >
                  <Heart fill={favorites.includes(selectedProvider.id) ? 'currentColor' : 'none'} />
                </button>
              </div>

              <p className="provider-bio">{selectedProvider.bio}</p>

              <div className="detail-stats">
                <div>
                  <b>{selectedProvider.eta}</b>
                  <small>Arrivée estimée</small>
                </div>
                <div>
                  <b>{selectedProvider.distance}</b>
                  <small>Distance</small>
                </div>
                <div>
                  <b>{selectedProvider.price}</b>
                  <small>Prix total TTC</small>
                </div>
              </div>

              <h2 className="subheading">Services & équipements</h2>
              <div className="tag-list">
                {selectedProvider.services.map((srv) => (
                  <span key={srv}>{srv}</span>
                ))}
              </div>
            </div>

            <div className="action-buttons-stack">
              {selectedProvider.available === false && (
                <div className="busy-banner">
                  <AlertCircle size={16} />
                  <span>
                    {selectedProvider.name} est déjà en intervention. L’appel et la demande seront de nouveau
                    possibles dès qu’il sera disponible.
                  </span>
                </div>
              )}
              <PrimaryButton onClick={() => go('provider-call')} disabled={selectedProvider.available === false}>
                <Phone size={17} /> Appeler ({selectedProvider.phoneDisplay})
              </PrimaryButton>
              {(isDepanneur || mechanicAllowsRequest) && (
                <PrimaryButton
                  outline
                  disabled={selectedProvider.available === false}
                  onClick={() => (isDepanneur ? handleDepanneurDirectIntervention() : go('request'))}
                >
                  Demander une intervention <ArrowRight size={17} />
                </PrimaryButton>
              )}
              <PrimaryButton outline onClick={() => go('chat')}>
                <MessageCircle size={17} /> Envoyer un message
              </PrimaryButton>
            </div>
          </div>

          <div>
            <h2 className="subheading">Position de {selectedProvider.name}</h2>
            <p className="muted">{selectedProvider.address}</p>
            <InteractiveMap
              tall
              selectedProvider={selectedProvider}
              showRoute
              customCenter={driverCenter}
              customLabel={driverLabel}
            />
          </div>
        </div>
      </div>
    </>
  );
}
