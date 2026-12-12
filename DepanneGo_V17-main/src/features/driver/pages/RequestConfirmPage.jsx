import React, { useState } from 'react';
import { ArrowRight, CheckCircle2 } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { driverService } from '../services/driverService.js';

export default function RequestConfirmPage() {
  const {
    selectedProvider,
    activeRequest,
    setActiveRequest,
    activeRequestId,
    problem,
    vehicleInput,
    refreshDriverRequests
  } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();
  const [cancelling, setCancelling] = useState(false);

  const handleCancel = async () => {
    if (!activeRequest?.id) {
      go('home');
      return;
    }
    setCancelling(true);
    try {
      const updated = await driverService.cancelRequest(activeRequest.id, 'Annulée par le conducteur');
      setActiveRequest(updated);
      await refreshDriverRequests();
      notify('Demande annulée.');
      go('home');
    } catch (error) {
      notify(error?.message || "Impossible d'annuler cette demande.");
    } finally {
      setCancelling(false);
    }
  };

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
            Votre demande a été transmise à{' '}
            <b>{activeRequest?.providerName || selectedProvider?.name || 'Prestataire'}</b> avec
            votre position GPS.
          </p>
          <div className="confirmation-card">
            <div>
              <span>NUMÉRO DE DEMANDE</span>
              <b>{activeRequest?.referenceCode || activeRequestId || '—'}</b>
            </div>
            <div>
              <span>PRESTATAIRE</span>
              <b>{activeRequest?.providerName || selectedProvider?.name || '—'}</b>
            </div>
            <div>
              <span>TYPE DE PANNE</span>
              <b>{activeRequest?.problemLabel || problem}</b>
            </div>
            <div>
              <span>VÉHICULE</span>
              <b>{activeRequest?.vehicleLabel || vehicleInput || '—'}</b>
            </div>
            <div>
              <span>TARIF ESTIMÉ (SERVEUR)</span>
              <b>{activeRequest?.priceFormatted || selectedProvider?.price || '—'}</b>
            </div>
            <div>
              <span>STATUT</span>
              <b className="green-text">{activeRequest?.statusLabel || 'En attente'}</b>
            </div>
          </div>
          <PrimaryButton onClick={() => go('tracking')}>
            Suivre ma demande <ArrowRight size={17} />
          </PrimaryButton>
          <PrimaryButton
            outline
            onClick={() => {
              notify('Demande enregistrée.');
              go('home');
            }}
          >
            Terminé
          </PrimaryButton>
          <PrimaryButton outline red onClick={handleCancel} disabled={cancelling}>
            {cancelling ? 'Annulation...' : 'Annuler la demande'}
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
