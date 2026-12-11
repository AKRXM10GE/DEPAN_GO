import React from 'react';
import { ArrowRight, CheckCircle2 } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';

export default function RequestConfirmPage() {
  const { selectedProvider, activeRequestId, problem, vehicleInput } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  return (
    <>
      <PageHeader title="Confirmation" backTarget="request" />
      <div className="page">
        <div className="auth-card">
          <div className="success-icon">
            <CheckCircle2 size={36} />
          </div>
          <h1 className="center">Demande envoyée !</h1>
          <p className="muted center">
            Votre demande a été transmise à <b>{selectedProvider.name}</b> avec votre position GPS.
          </p>
          <div className="confirmation-card">
            <div>
              <span>NUMÉRO DE DEMANDE</span>
              <b>{activeRequestId}</b>
            </div>
            <div>
              <span>PRESTATAIRE</span>
              <b>{selectedProvider.name}</b>
            </div>
            <div>
              <span>TYPE DE PANNE</span>
              <b>{problem}</b>
            </div>
            <div>
              <span>VÉHICULE</span>
              <b>{vehicleInput}</b>
            </div>
            <div>
              <span>STATUT</span>
              <b className="green-text">Synchronisée · En route ({selectedProvider.eta})</b>
            </div>
          </div>
          <PrimaryButton onClick={() => go('tracking')}>
            Suivre ma demande <ArrowRight size={17} />
          </PrimaryButton>
          <PrimaryButton
            outline
            onClick={() => {
              notify('Demande confirmée.');
              go('home');
            }}
          >
            Terminé
          </PrimaryButton>
          <PrimaryButton
            outline
            red
            onClick={() => {
              notify('Demande annulée.');
              go('home');
            }}
          >
            Annuler la demande
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
