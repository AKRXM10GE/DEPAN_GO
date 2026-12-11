import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import LocationPicker from '../../../components/maps/LocationPicker.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useDriverProviders } from '../hooks/useDriverProviders.js';

export default function GpsMapPage() {
  const { driverLocation, setDriverLocation, driverCenter, driverLabel, selectedProvider, setSelectedProvider } =
    useAppData();
  const { mapProviders } = useDriverProviders();
  const { go } = useNavigation();

  return (
    <>
      <PageHeader title="Suivi GPS en temps réel" backTarget="home" />
      <div className="page">
        <div className="section-heading" style={{ marginTop: 0 }}>
          <h1>Suivi GPS en temps réel</h1>
        </div>
        <LocationPicker value={driverLocation} onChange={setDriverLocation} />
        <div className="gps-only-container">
          <InteractiveMap
            customCenter={driverCenter}
            customLabel={driverLabel}
            tall
            providers={mapProviders}
            selectedProvider={selectedProvider}
            showRoute
            onSelectProvider={(p) => {
              setSelectedProvider(p);
              go('provider-detail');
            }}
          />
        </div>
      </div>
    </>
  );
}
