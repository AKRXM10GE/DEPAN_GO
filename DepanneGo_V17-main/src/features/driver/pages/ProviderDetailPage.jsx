import React, { useEffect, useState } from 'react';
import { AlertCircle, ArrowRight, Heart, MessageCircle, Phone, Star } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import Photo from '../../../components/common/Photo.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { SCENES } from '../../../constants/photos.js';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { useDriverProviders } from '../hooks/useDriverProviders.js';
import { driverService, formatPriceDzd } from '../services/driverService.js';

export default function ProviderDetailPage() {
  const {
    selectedProvider,
    favorites,
    toggleFavorite,
    driverCenter,
    driverLabel,
    vehicleInput,
    setActiveRequest,
    setLiveCountdownSec,
    refreshDriverRequests
  } = useAppData();
  const { mechanicAllowsRequest } = useDriverProviders();
  const { go } = useNavigation();
  const { notify } = useToast();

  const [providerServices, setProviderServices] = useState([]);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!selectedProvider?.id) return undefined;
    let active = true;
    driverService
      .listProviderServices(selectedProvider.id)
      .then((items) => {
        if (active) setProviderServices(items);
      })
      .catch(() => {
        if (active) setProviderServices([]);
      });
    return () => {
      active = false;
    };
  }, [selectedProvider?.id]);

  if (!selectedProvider) {
    return (
      <>
        <PageHeader title="Profil du professionnel" backTarget="providers" />
        <div className="page">
          <p className="empty">Aucun prestataire sélectionné.</p>
        </div>
      </>
    );
  }

  const isDepanneur = selectedProvider.type === 'depanneur';
  const backRoute = isDepanneur ? 'providers' : 'mechanics';

  const handleDepanneurDirectIntervention = async () => {
    setSubmitting(true);
    try {
      const created = await driverService.createAssistanceRequest({
        providerType: 'DEPANNEUR',
        providerId: selectedProvider.id,
        problem: 'Autre',
        vehicle: vehicleInput || 'Véhicule particulier',
        description: 'Demande de dépannage immédiat (Live Dispatch)',
        location: driverLabel || 'Alger Centre',
        coords: driverCenter || [36.7538, 3.0588]
      });
      setActiveRequest(created);
      setLiveCountdownSec(342);
      await refreshDriverRequests();
      go('depanneur-live-tracking');
      notify(`Demande ${created.referenceCode} envoyée à ${selectedProvider.name}`);
    } catch (error) {
      notify(error?.message || "Impossible d'envoyer la demande.");
    } finally {
      setSubmitting(false);
    }
  };

  const serviceTags =
    providerServices.length > 0
      ? providerServices.map((ps) => {
          const base = ps.service?.name || 'Service';
          return ps.custom_price != null ? `${base} (${formatPriceDzd(ps.custom_price)})` : base;
        })
      : selectedProvider.services || [];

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
                    <Star size={13} fill="currentColor" /> {selectedProvider.rating} (
                    {selectedProvider.reviewsCount} avis) · Vérifié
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
                  <small>Tarif de base</small>
                </div>
              </div>

              <h2 className="subheading">Services & équipements</h2>
              <div className="tag-list">
                {serviceTags.length > 0 ? (
                  serviceTags.map((srv) => <span key={srv}>{srv}</span>)
                ) : (
                  <span className="muted">Aucun service catalogue renseigné</span>
                )}
              </div>
            </div>

            <div className="action-buttons-stack">
              {selectedProvider.available === false && (
                <div className="busy-banner">
                  <AlertCircle size={16} />
                  <span>
                    {selectedProvider.name} est actuellement indisponible ou hors ligne.
                  </span>
                </div>
              )}
              <PrimaryButton
                onClick={() => go('provider-call')}
                disabled={!selectedProvider.phone}
              >
                <Phone size={17} /> Appeler ({selectedProvider.phoneDisplay})
              </PrimaryButton>
              {(isDepanneur || mechanicAllowsRequest) && (
                <PrimaryButton
                  outline
                  disabled={selectedProvider.available === false || submitting}
                  onClick={() => (isDepanneur ? handleDepanneurDirectIntervention() : go('request'))}
                >
                  {submitting ? 'Envoi en cours...' : 'Demander une intervention'}{' '}
                  <ArrowRight size={17} />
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
              showRoute={Boolean(selectedProvider.coords)}
              customCenter={driverCenter}
              customLabel={driverLabel}
            />
          </div>
        </div>
      </div>
    </>
  );
}
