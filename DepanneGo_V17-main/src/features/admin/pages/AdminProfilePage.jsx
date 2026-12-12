import React, { useState } from 'react';
import { LogOut } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import Field from '../../../components/forms/Field.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { getInitials } from '../../../utils/formatters.js';
import { adminService } from '../services/adminService.js';

export default function AdminProfilePage() {
  const { adminProfile, applyAuthenticatedUser, logout } = useAuth();
  const { go } = useNavigation();
  const { notify } = useToast();

  const [name, setName] = useState(adminProfile.name || '');
  const [phone, setPhone] = useState(adminProfile.phone || '');
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    if (!name.trim()) {
      notify('Le nom est requis.');
      return;
    }
    setSaving(true);
    try {
      const updatedUser = await adminService.updateAdminProfile({
        full_name: name.trim(),
        phone: phone.trim()
      });
      applyAuthenticatedUser(updatedUser);
      notify('Profil administrateur enregistré');
    } catch (err) {
      notify(err?.message || 'Impossible de mettre à jour le profil.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <PageHeader title="Profil administrateur" backTarget="admin-dashboard" />
      <div className="page">
        <div className="auth-card">
          <div className="profile-top">
            <Avatar src={null} initials={getInitials(name || 'AD')} large />
            <h2>{adminProfile.name || 'Administrateur'}</h2>
            <span>Compte Administrateur Principal</span>
          </div>
          <Field
            label="NOM"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Field
            label="ADRESSE EMAIL"
            value={adminProfile.email}
            disabled
            onChange={() => {}}
          />
          <Field
            label="TÉLÉPHONE"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
          />
          <PrimaryButton onClick={handleSave} disabled={saving}>
            {saving ? 'Enregistrement...' : 'Enregistrer les informations'}
          </PrimaryButton>
          <PrimaryButton
            outline
            red
            onClick={async () => {
              await logout();
              go('login');
            }}
          >
            <LogOut size={17} /> Déconnexion
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
