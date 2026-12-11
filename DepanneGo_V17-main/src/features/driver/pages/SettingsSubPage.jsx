import React from 'react';
import { ChevronRight } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { useToast } from '../../../context/ToastContext.jsx';

const CONFIG = {
  payments: {
    title: 'Moyens de paiement',
    items: [
      'Mastercard •••• 1234 (Par défaut)',
      'Paiement en espèces à l’intervention',
      'Ajouter une carte CIB / Edahabia'
    ]
  },
  privacy: {
    title: 'Confidentialité et sécurité',
    items: [
      'Changer le mot de passe',
      'Partage de position GPS uniquement pendant l’intervention',
      'Authentification à deux facteurs'
    ]
  },
  help: {
    title: 'Aide et assistance',
    items: [
      'Centre d’aide Dépanne Go',
      'Contacter le support d’urgence 24/7',
      'Conditions générales d’utilisation'
    ]
  }
};

export default function SettingsSubPage({ type }) {
  const { notify } = useToast();
  const { title, items } = CONFIG[type] || CONFIG.help;

  return (
    <>
      <PageHeader title={title} backTarget="profile" />
      <div className="page">
        <h1>{title}</h1>
        {items.map((t) => (
          <button
            type="button"
            className="settings-row"
            key={t}
            onClick={() => notify(`${t} — Paramètre enregistré`)}
          >
            <span>{t}</span>
            <ChevronRight size={17} />
          </button>
        ))}
      </div>
    </>
  );
}
