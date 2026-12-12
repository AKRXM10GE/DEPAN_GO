import React, { useCallback, useEffect, useState } from 'react';
import { Phone, Plus, Send } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { messagingService } from '../../shared/services/messagingService.js';

export default function ChatPage() {
  const { userProfile } = useAuth();
  const { selectedProvider, activeRequest } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  const [conversation, setConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [draft, setDraft] = useState('');

  const loadConversationAndMessages = useCallback(async () => {
    try {
      const convs = await messagingService.listConversations();
      const matched =
        convs.find((c) => activeRequest?.id && c.service_request_id === activeRequest.id) ||
        convs.find((c) => selectedProvider?.name && c.provider_name === selectedProvider.name) ||
        convs[0] ||
        null;

      setConversation(matched);
      if (matched) {
        const pageData = await messagingService.listMessages(matched.id);
        setMessages(pageData?.results || []);
        if (matched.unread_count > 0) {
          await messagingService.markConversationRead(matched.id).catch(() => {});
        }
      } else {
        setMessages([]);
      }
    } catch {
      // handled silently on poll
    } finally {
      setLoading(false);
    }
  }, [activeRequest?.id, selectedProvider?.name]);

  useEffect(() => {
    loadConversationAndMessages();
    const timer = setInterval(loadConversationAndMessages, 5000);
    return () => clearInterval(timer);
  }, [loadConversationAndMessages]);

  const sendMessage = async () => {
    const value = draft.trim();
    if (!value || !conversation?.id) return;
    setSending(true);
    try {
      const created = await messagingService.sendMessage(conversation.id, value);
      setMessages((prev) => [...prev, created]);
      setDraft('');
    } catch (error) {
      notify(error?.message || "Impossible d'envoyer le message.");
    } finally {
      setSending(false);
    }
  };

  return (
    <>
      <PageHeader title="Messagerie" backTarget="provider-detail" />
      <div className="chat-container">
        {selectedProvider && (
          <div className="chat-contact">
            <Avatar src={selectedProvider.photo} initials={selectedProvider.initials} />
            <div>
              <b>{conversation?.provider_name || selectedProvider.name}</b>
              <small>
                <i /> {conversation ? `Demande ${conversation.reference_code}` : selectedProvider.job}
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
        )}

        <div className="chat-messages">
          {loading && <p className="muted">Chargement des messages...</p>}
          {!loading && !conversation && (
            <p className="empty">
              Aucune conversation active. Créez d’abord une demande d’intervention pour discuter avec ce professionnel.
            </p>
          )}
          {!loading && conversation && messages.length === 0 && (
            <p className="muted">Aucun message pour le moment. Démarrez la conversation.</p>
          )}
          {messages.map((m) => {
            const isMine = m.sender_id === userProfile.id;
            const timeLabel = m.created_at
              ? new Date(m.created_at).toLocaleTimeString('fr-FR', {
                  hour: '2-digit',
                  minute: '2-digit'
                })
              : '';
            return (
              <div className={`message-row ${isMine ? 'mine' : ''}`} key={m.id}>
                <div className="message-bubble">
                  {m.content}
                  <small>
                    {timeLabel} {isMine ? (m.is_read ? '✓✓' : '✓') : ''}
                  </small>
                </div>
              </div>
            );
          })}
        </div>

        <div className="chat-compose">
          <button
            type="button"
            className="attach"
            onClick={() => notify('Partage de position GPS disponible via votre demande.')}
            aria-label="Joindre"
          >
            <Plus size={20} />
          </button>
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
            placeholder={conversation ? 'Écrire un message...' : 'Conversation indisponible'}
            disabled={!conversation || sending}
          />
          <button
            type="button"
            className="send-btn"
            onClick={sendMessage}
            disabled={!conversation || !draft.trim() || sending}
          >
            <Send size={17} />
          </button>
        </div>
      </div>
    </>
  );
}
