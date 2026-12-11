import React from 'react';
import { Star } from 'lucide-react';
import Avatar from '../../../components/common/Avatar.jsx';

export default function MechanicCard({ mechanic, canRequest, onSelect, onRequest, onContact }) {
  return (
    <div className="mechanic-card-box">
      <div className="mechanic-card-top" onClick={() => onSelect(mechanic)}>
        <Avatar src={mechanic.photo} initials={mechanic.initials} />
        <div>
          <b>{mechanic.name}</b>
          <small>{mechanic.job}</small>
          <small className="provider-meta">
            <Star size={11} fill="currentColor" /> {mechanic.rating} · {mechanic.city} · {mechanic.eta}
          </small>
        </div>
      </div>
      <div className="mechanic-card-btns">
        {canRequest && (
          <button type="button" className="btn btn-outline" onClick={() => onRequest(mechanic)}>
            Demande
          </button>
        )}
        <button type="button" className="btn" onClick={() => onContact(mechanic)}>
          Contacter
        </button>
      </div>
    </div>
  );
}
