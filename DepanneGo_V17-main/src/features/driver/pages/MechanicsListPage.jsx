import React from 'react';
import { Search } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import LocationPicker from '../../../components/maps/LocationPicker.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import MechanicCard from '../components/MechanicCard.jsx';
import { useDriverProviders } from '../hooks/useDriverProviders.js';

export default function MechanicsListPage() {
  const { driverLocation, setDriverLocation, driverCenter, driverLabel, selectedProvider, setSelectedProvider } =
    useAppData();
  const {
    search,
    setSearch,
    filteredMechanics,
    providersLoading,
    providersError
  } = useDriverProviders();
  const { go } = useNavigation();

  return (
    <>
      <PageHeader
        title="Mécanicien Service"
        backTarget="home"
        headerClass="mechanics-header"
        backClass="mechanics-back-btn"
      />
      <div className="page">
        <div className="eyebrow">NEON NAVIGATOR · MÉCANICIEN SERVICES</div>
        <h1>Mécaniciens & Diagnostics à proximité</h1>

        <div className="search-input">
          <Search size={17} />
          <input
            placeholder="Rechercher Rafik diagnostic, Turbo Expert, garage..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <div className="desktop-two-col">
          <div>
            <h2 className="subheading">Carte interactive des mécaniciens</h2>
            <LocationPicker value={driverLocation} onChange={setDriverLocation} />
            <InteractiveMap
              customCenter={driverCenter}
              customLabel={driverLabel}
              tall
              providers={filteredMechanics}
              selectedProvider={selectedProvider}
              onSelectProvider={(p) => {
                setSelectedProvider(p);
                go('provider-detail');
              }}
            />
          </div>

          <div>
            <h2 className="subheading">{filteredMechanics.length} ateliers et mécaniciens mobiles</h2>
            {providersLoading && <p className="muted">Chargement des mécaniciens...</p>}
            {providersError && <p className="empty">{providersError}</p>}
            {!providersLoading && !providersError && filteredMechanics.length === 0 && (
              <p className="empty">Aucun mécanicien approuvé disponible pour le moment.</p>
            )}
            {filteredMechanics.map((m) => (
              <MechanicCard
                key={m.id}
                mechanic={m}
                canRequest={m.allowsDirectRequest}
                onSelect={(item) => {
                  setSelectedProvider(item);
                  go('provider-detail');
                }}
                onRequest={(item) => {
                  setSelectedProvider(item);
                  go('request');
                }}
                onContact={(item) => {
                  setSelectedProvider(item);
                  go('chat');
                }}
              />
            ))}
          </div>
        </div>
      </div>
    </>
  );
}
