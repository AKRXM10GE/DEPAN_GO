import React, { useCallback, useEffect, useState } from 'react';
import { Phone, Plus, Send } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import { isWorkerRole } from '../../../constants/roles.js';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { getInitials } from '../../../utils/formatters.js';
import { messagingService } from '../../shared/services/messagingService.js';

export default function ChatPage() {
  const { userProfile, role } = useAuth();
  const { selectedProvider, activeRequest, chatRequestId, setChatRequestId } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  const isWorker = isWorkerRole(role);
  const [conversations, setConversations] = useState([]);
  const [conversation, setConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [draft, setDraft] = useState('');

  const loadConversationAndMessages = useCallback(async () => {
    try {
      const convs = await messagingService.listConversations();
      setConversations(convs);

      const targetReqId = chatRequestId || activeRequest?.id;
      const matched =
        convs.find((c) => targetReqId && c.service_request_id === targetReqId) ||
        (!isWorker &&
          convs.find((c) => selectedProvider?.name && c.provider_name === selectedProvider.name)) ||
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
  }, [activeRequest?.id, chatRequestId, isWorker, selectedProvider?.name]);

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

  const contactName = isWorker
    ? conversation?.driver_name || 'Client'
    : conversation?.provider_name || selectedProvider?.name || 'Professionnel';
  const contactInitials = getInitials(contactName);
  const contactPhoto = isWorker ? null : selectedProvider?.photo || null;

  return (
    <>
      <PageHeader
        title="Messagerie"
        backTarget={isWorker ? 'worker-requests' : 'provider-detail'}
      />
      <div className="chat-container">
        {conversations.length > 1 && (
          <div className="role-pills" style={{ padding: '8px 14px', overflowX: 'auto' }}>
            {conversations.map((conv) => (
              <button
                type="button"
                key={conv.id}
                className={conversation?.id === conv.id ? 'selected' : ''}
                onClick={() => setChatRequestId(conv.service_request_id)}
              >
                {conv.reference_code} · {isWorker ? conv.driver_name : conv.provider_name}
                {conv.unread_count > 0 ? ` (${conv.unread_count})` : ''}
              </button>
            ))}
          </div>
        )}

        {(conversation || (!isWorker && selectedProvider)) && (
          <div className="chat-contact">
            <Avatar src={contactPhoto} initials={contactInitials} />
            <div>
              <b>{contactName}</b>
              <small>
                <i />{' '}
                {conversation
                  ? `Demande ${conversation.reference_code}`
                  : selectedProvider?.job || 'Messagerie'}
              </small>
            </div>
            {!isWorker && (
              <button
                type="button"
                className="round-action"
                onClick={() => go('provider-call')}
                aria-label="Appeler"
              >
                <Phone size={17} />
              </button>
            )}
          </div>
        )}

        <div className="chat-messages">
          {loading && <p className="muted">Chargement des messages...</p>}
          {!loading && !conversation && (
            <p className="empty">
              {isWorker
                ? 'Aucune conversation active. Les discussions apparaissent dès qu’un conducteur crée une demande.'
                : 'Aucune conversation active. Créez d’abord une demande d’intervention pour discuter avec ce professionnel.'}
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
