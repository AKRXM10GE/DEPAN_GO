import React from 'react';
import { Heart, MessageCircle, Phone, Star } from 'lucide-react';
import Avatar from '../common/Avatar.jsx';

export default function ProviderCard({ item, onClick, onCall, onChat, isFavorite, onToggleFav }) {
  return (
    <div className="provider-card-wrap">
      <button type="button" className="provider" onClick={onClick}>
        <Avatar src={item.photo} initials={item.initials} />
        <span className="provider-main">
          <b>{item.name}</b>
          <small>{item.job}</small>
          <small className="provider-meta">
            <Star size={11} fill="currentColor" /> {item.rating} · {item.distance} ·{' '}
            <span className={item.available ? 'status-pill-on' : 'status-pill-off'}>
              {item.available ? 'Disponible' : 'En intervention'}
            </span>
          </small>
        </span>
        <span className="eta">{item.eta}</span>
      </button>
      {(onCall || onChat || onToggleFav) && (
        <div className="provider-quick-actions">
          {onChat && (
            <button type="button" className="mini-action-btn" onClick={() => onChat(item)}>
              <MessageCircle size={13} /> Message
            </button>
          )}
          {onCall && (
            <button
              type="button"
              className="mini-action-btn accent"
              onClick={() => onCall(item)}
              disabled={item.available === false}
              title={item.available === false ? 'En intervention : indisponible pour le moment' : undefined}
            >
              <Phone size={13} /> {item.available === false ? 'Indisponible' : 'Appeler'}
            </button>
          )}
          {onToggleFav && (
            <button
              type="button"
              className="mini-action-btn icon-only"
              onClick={() => onToggleFav(item.id)}
              aria-label="Favori"
            >
              <Heart size={13} fill={isFavorite ? 'currentColor' : 'none'} />
            </button>
          )}
        </div>
      )}
    </div>
  );
}
