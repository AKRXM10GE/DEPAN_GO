import React, { useState } from 'react';
import { Phone, Plus, Send } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';

export default function ChatPage() {
  const { selectedProvider, messages, setMessages } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();
  const [draft, setDraft] = useState('');

  const sendMessage = () => {
    const value = draft.trim();
    if (!value) return;
    const now = new Date().toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
    setMessages((m) => [...m, { id: Date.now(), from: 'me', text: value, time: now }]);
    setDraft('');
    setTimeout(() => {
      setMessages((m) => [
        ...m,
        {
          id: Date.now() + 1,
          from: 'them',
          text: `Bien reçu (${selectedProvider.name}). Je suis en route vers votre position GPS.`,
          time: new Date().toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    }, 800);
  };

  return (
    <>
      <PageHeader title="Messagerie" backTarget="provider-detail" />
      <div className="chat-container">
        <div className="chat-contact">
          <Avatar src={selectedProvider.photo} initials={selectedProvider.initials} />
          <div>
            <b>{selectedProvider.name}</b>
            <small>
              <i /> En ligne · {selectedProvider.job}
            </small>
          </div>
          <button
            type="button"
            className="round-action"
            onClick={() => go('provider-call')}
            aria-label="Appeler"
          >
            <Phone size={17} />
          </button>
        </div>

        <div className="chat-messages">
          {messages.map((m) => (
            <div className={`message-row ${m.from === 'me' ? 'mine' : ''}`} key={m.id}>
              <div className="message-bubble">
                {m.text}
                <small>
                  {m.time} {m.from === 'me' ? '✓✓' : ''}
                </small>
              </div>
            </div>
          ))}
        </div>

        <div className="chat-compose">
          <button
            type="button"
            className="attach"
            onClick={() => notify('Partage de position GPS envoyé dans la conversation.')}
            aria-label="Joindre"
          >
            <Plus size={20} />
          </button>
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
            placeholder="Écrire un message..."
          />
          <button type="button" className="send-btn" onClick={sendMessage} disabled={!draft.trim()}>
            <Send size={17} />
          </button>
        </div>
      </div>
    </>
  );
}
