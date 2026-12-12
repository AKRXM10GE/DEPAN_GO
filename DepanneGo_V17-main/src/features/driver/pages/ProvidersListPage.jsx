import React from 'react';
import { Search, Settings } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import LocationPicker from '../../../components/maps/LocationPicker.jsx';
import ProviderCard from '../../../components/ui/ProviderCard.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useDriverProviders } from '../hooks/useDriverProviders.js';

export default function ProvidersListPage() {
  const {
    driverLocation,
    setDriverLocation,
    driverCenter,
    driverLabel,
    selectedProvider,
    setSelectedProvider,
    favorites,
    toggleFavorite
  } = useAppData();
  const {
    search,
    setSearch,
    onlyAvailable,
    setOnlyAvailable,
    filteredDepanneurs,
    providersLoading,
    providersError
  } = useDriverProviders();
  const { go } = useNavigation();

  return (
    <>
      <PageHeader title="Dépannage Service" backTarget="home" />
      <div className="page">
        <div className="eyebrow">NEON NAVIGATOR · PREMIUM ROADSIDE HUD</div>
        <h1>Dépanneurs disponibles</h1>

        <div className="filter-bar-row">
          <div className="search-input">
            <Search size={17} />
            <input
              placeholder="Rechercher Zineddine, Fares, ville..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <button
            type="button"
            className={`filter-btn ${onlyAvailable ? 'filter-active' : ''}`}
            onClick={() => setOnlyAvailable((v) => !v)}
          >
            <Settings size={15} /> {onlyAvailable ? 'Disponibles uniquement' : 'Tout voir'}
          </button>
        </div>

        <div className="desktop-two-col">
          <div>
            <div className="section-heading">
              <h2>{filteredDepanneurs.length} dépanneurs à proximité</h2>
            </div>
            {filteredDepanneurs.map((p) => (
              <ProviderCard
                key={p.id}
                item={p}
                isFavorite={favorites.includes(p.id)}
                onToggleFav={toggleFavorite}
                onClick={() => {
                  setSelectedProvider(p);
                  go('provider-detail');
                }}
                onCall={(item) => {
                  setSelectedProvider(item);
                  go('provider-call');
                }}
              />
            ))}
            {providersLoading && <p className="muted">Chargement des dépanneurs...</p>}
            {providersError && <p className="empty">{providersError}</p>}
            {!providersLoading && !providersError && filteredDepanneurs.length === 0 && (
              <p className="empty">Aucun dépanneur ne correspond à votre recherche.</p>
            )}
          </div>

          <div>
            <div className="section-heading">
              <h2>Localisation en direct</h2>
            </div>
            <LocationPicker value={driverLocation} onChange={setDriverLocation} />
            <InteractiveMap
              customCenter={driverCenter}
              customLabel={driverLabel}
              tall
              providers={filteredDepanneurs}
              selectedProvider={selectedProvider}
              onSelectProvider={(p) => {
                setSelectedProvider(p);
                go('provider-detail');
              }}
            />
          </div>
        </div>
      </div>
    </>
  );
}
