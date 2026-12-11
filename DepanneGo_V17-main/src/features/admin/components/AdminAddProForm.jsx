import React, { useState } from 'react';
import { ArrowRight } from 'lucide-react';
import Field from '../../../components/forms/Field.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { ALGIERS_PLACES } from '../../../constants/algiersPlaces.js';
import { ROLES } from '../../../constants/roles.js';

export default function AdminAddProForm({ onCreate, onCancel }) {
  const [data, setData] = useState({
    name: '',
    role: ROLES.DEPANNEUR,
    phone: '',
    email: '',
    commune: 'Alger Centre'
  });
  const [error, setError] = useState('');
  const set = (k) => (e) => setData((v) => ({ ...v, [k]: e.target.value }));

  return (
    <form
      className="auth-card admin-add-form"
      onSubmit={(e) => {
        e.preventDefault();
        if (!data.name.trim() || !data.phone.trim()) {
          setError('Le nom et le téléphone sont obligatoires.');
          return;
        }
        onCreate(data);
      }}
    >
      <div className="role-pills">
        {[ROLES.DEPANNEUR, ROLES.MECHANIC].map((r) => (
          <button
            type="button"
            key={r}
            className={data.role === r ? 'selected' : ''}
            onClick={() => setData((v) => ({ ...v, role: r }))}
          >
            {r}
          </button>
        ))}
      </div>
      <Field label="NOM COMPLET" placeholder="Ex: Karim Haddad" value={data.name} onChange={set('name')} />
      <Field label="TÉLÉPHONE" placeholder="+213 5X XX XX XX XX" value={data.phone} onChange={set('phone')} />
      <Field label="ADRESSE EMAIL" placeholder="karim@depannego.dz" type="email" value={data.email} onChange={set('email')} />
      <label className="field">
        <span>COMMUNE D’INTERVENTION (ALGER)</span>
        <select className="field-select" value={data.commune} onChange={set('commune')}>
          {ALGIERS_PLACES.map((pl) => (
            <option key={pl.name} value={pl.name}>
              {pl.name}
            </option>
          ))}
        </select>
      </label>
      {error && <p className="loc-error">{error}</p>}
      <div className="admin-actions">
        <PrimaryButton type="submit">
          Ajouter le {data.role.toLowerCase()} <ArrowRight size={17} />
        </PrimaryButton>
        <PrimaryButton outline onClick={onCancel}>
          Annuler
        </PrimaryButton>
      </div>
    </form>
  );
}
