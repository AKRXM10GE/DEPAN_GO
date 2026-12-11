import React, { useEffect } from 'react';
import { ArrowRight } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Field from '../../../components/forms/Field.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import LocationPicker from '../../../components/maps/LocationPicker.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { useDriverProviders } from '../hooks/useDriverProviders.js';
import { driverService } from '../services/driverService.js';

export default function RequestPage() {
  const { userProfile, userInitials } = useAuth();
  const {
    selectedProvider,
    driverLocation,
    setDriverLocation,
    driverCenter,
    driverLabel,
    problem,
    setProblem,
    vehicleInput,
    setVehicleInput,
    issueDescription,
    setIssueDescription,
    setActiveRequestId,
    setTrackingStep,
    setHistoryList,
    setWorkerRequests
  } = useAppData();
  const { mechanicAllowsRequest } = useDriverProviders();
  const { go } = useNavigation();
  const { notify } = useToast();

  useEffect(() => {
    if (selectedProvider?.type === 'mecanicien' && !mechanicAllowsRequest) {
      go('mechanics');
    }
  }, [selectedProvider, mechanicAllowsRequest, go]);

  const handleSendRequest = async () => {
    const created = await driverService.createAssistanceRequest({
      providerId: selectedProvider.id,
      vehicle: vehicleInput,
      problem,
      description: issueDescription,
      location: driverLabel || 'Alger Centre (position par défaut)',
      coords: driverCenter || [36.7538, 3.0588]
    });
    const newId = created.id;
    setActiveRequestId(`#${newId}`);
    setTrackingStep(2);

    const newHist = {
      id: newId,
      title: `${problem} · ${vehicleInput.split('·')[0].trim()}`,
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
        vehicle: vehicleInput,
        issue: `${problem} — ${issueDescription}`,
        location: driverLabel || 'Alger Centre (position par défaut)',
        coords: driverCenter || [36.7538, 3.0588],
        price: selectedProvider.price,
        status: 'pending',
        time: 'À l’instant'
      },
      ...prev
    ]);

    go('request-confirm');
    notify('Demande d’intervention envoyée !');
  };

  return (
    <>
      <PageHeader title="Demande de panne" backTarget="provider-detail" />
      <div className="page request-page">
        <div className="eyebrow">DEMANDE D’INTERVENTION</div>
        <h1>Décrivez votre situation</h1>

        <div className="desktop-two-col">
          <div>
            <div className="selected-pro-banner">
              <div>
                <small>PRESTATAIRE SÉLECTIONNÉ</small>
                <b>{selectedProvider.name}</b>
                <span>{selectedProvider.job}</span>
              </div>
              <button type="button" className="text-link" onClick={() => go('mechanics')}>
                CHANGER
              </button>
            </div>

            <Field
              label="VÉHICULE"
              placeholder="Renault Clio · 2018 · 00123-118-35"
              value={vehicleInput}
              onChange={(e) => setVehicleInput(e.target.value)}
            />

            <label className="field">
              <span>TYPE DE PROBLÈME</span>
              <div className="problem-list">
                {['Batterie', 'Moteur', 'Pneu', 'Carburant', 'Autre'].map((x) => (
                  <button
                    type="button"
                    className={problem === x ? 'chosen' : ''}
                    key={x}
                    onClick={() => setProblem(x)}
                  >
                    {x}
                  </button>
                ))}
              </div>
            </label>

            <label className="field">
              <span>DÉCRIVEZ LA SITUATION</span>
              <textarea
                rows="3"
                value={issueDescription}
                onChange={(e) => setIssueDescription(e.target.value)}
                placeholder="Décrivez précisément la panne..."
              />
            </label>
          </div>

          <div>
            <h2 className="subheading">Ma position GPS sera partagée</h2>
            <LocationPicker value={driverLocation} onChange={setDriverLocation} />
            <InteractiveMap
              tall
              selectedProvider={selectedProvider}
              customCenter={driverCenter}
              customLabel={driverLabel}
            />
            <PrimaryButton onClick={handleSendRequest}>
              Envoyer la demande <ArrowRight size={17} />
            </PrimaryButton>
          </div>
        </div>
      </div>
    </>
  );
}
