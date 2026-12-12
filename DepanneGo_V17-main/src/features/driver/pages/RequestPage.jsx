import React, { useEffect, useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Field from '../../../components/forms/Field.jsx';
import InteractiveMap from '../../../components/maps/InteractiveMap.jsx';
import LocationPicker from '../../../components/maps/LocationPicker.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { useDriverProviders } from '../hooks/useDriverProviders.js';
import { driverService } from '../services/driverService.js';

export default function RequestPage() {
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
    setActiveRequest,
    refreshDriverRequests
  } = useAppData();
  const { mechanicAllowsRequest } = useDriverProviders();
  const { go } = useNavigation();
  const { notify } = useToast();
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!selectedProvider || (selectedProvider.type === 'mecanicien' && !mechanicAllowsRequest)) {
      go('mechanics');
    }
  }, [selectedProvider, mechanicAllowsRequest, go]);

  if (!selectedProvider) return null;

  const handleSendRequest = async () => {
    setSubmitting(true);
    try {
      const created = await driverService.createAssistanceRequest({
        providerType: selectedProvider.providerType || 'MECHANIC',
        providerId: selectedProvider.id,
        problem,
        vehicle: vehicleInput,
        description: issueDescription,
        location: driverLabel || 'Alger Centre',
        coords: driverCenter || [36.7538, 3.0588]
      });
      setActiveRequest(created);
      await refreshDriverRequests();
      go('request-confirm');
      notify(`Demande ${created.referenceCode} envoyée !`);
    } catch (error) {
      notify(error?.message || "Impossible d'envoyer la demande.");
    } finally {
      setSubmitting(false);
    }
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
            <PrimaryButton onClick={handleSendRequest} disabled={submitting}>
              {submitting ? 'Envoi en cours...' : 'Envoyer la demande'} <ArrowRight size={17} />
            </PrimaryButton>
          </div>
        </div>
      </div>
    </>
  );
}
