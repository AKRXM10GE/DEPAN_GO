import React, { useEffect, useState } from 'react';
import { MessageCircle, Mic, PhoneCall, PhoneOff, Volume2 } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { formatDuration } from '../../../utils/formatters.js';

export default function ProviderCallPage() {
  const { selectedProvider } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  const [callMuted, setCallMuted] = useState(false);
  const [callSpeaker, setCallSpeaker] = useState(false);
  const [callSeconds, setCallSeconds] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setCallSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  if (!selectedProvider) {
    return (
      <>
        <PageHeader title="Appel en cours" backTarget="providers" />
        <div className="page">
          <p className="empty">Aucun prestataire sélectionné.</p>
        </div>
      </>
    );
  }

  return (
    <>
      <PageHeader title="Appel en cours" backTarget="provider-detail" />
      <div className="page call-page">
        <div className="call-hud-card">
          <div className="live-status">
            <i /> LIGNE DIRECTE SÉCURISÉE <b>{formatDuration(callSeconds)}</b>
          </div>

          <div className="call-avatar-ring">
            <Avatar src={selectedProvider.photo} initials={selectedProvider.initials} xl />
          </div>

          <h1>{selectedProvider.name}</h1>
          <p className="call-subtitle">{selectedProvider.job}</p>
          <span className="license-tag">{selectedProvider.license}</span>
          <p className="call-phone-number">{selectedProvider.phoneDisplay}</p>

          <div className="call-info-strip">
            <div>
              <small>DISTANCE</small>
              <b>{selectedProvider.distance}</b>
            </div>
            <div>
              <small>ETA</small>
              <b>{selectedProvider.eta}</b>
            </div>
            <div>
              <small>TARIF</small>
              <b>{selectedProvider.price}</b>
            </div>
          </div>

          <div className="call-controls">
            <button
              type="button"
              className={`call-ctrl-btn ${callMuted ? 'active' : ''}`}
              onClick={() => {
                setCallMuted((v) => !v);
                notify(callMuted ? 'Micro réactivé' : 'Micro coupé');
              }}
            >
              <Mic size={20} />
              <small>Muet</small>
            </button>

            <a
              href={`tel:${selectedProvider.phone}`}
              className="call-dial-btn"
              onClick={() => notify(`Appel téléphonique lancé vers ${selectedProvider.phoneDisplay}`)}
            >
              <PhoneCall size={24} />
              <span>Appeler</span>
            </a>

            <button
              type="button"
              className={`call-ctrl-btn ${callSpeaker ? 'active' : ''}`}
              onClick={() => {
                setCallSpeaker((v) => !v);
                notify(callSpeaker ? 'Haut-parleur désactivé' : 'Haut-parleur activé');
              }}
            >
              <Volume2 size={20} />
              <small>Haut-parleur</small>
            </button>
          </div>

          <div className="call-bottom-actions">
            <PrimaryButton outline onClick={() => go('chat')}>
              <MessageCircle size={17} /> Basculer vers le chat
            </PrimaryButton>
            <PrimaryButton red onClick={() => go('provider-detail')}>
              <PhoneOff size={17} /> Raccrocher
            </PrimaryButton>
          </div>
        </div>
      </div>
    </>
  );
}
