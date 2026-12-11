import React, { useState } from 'react';
import { ArrowRight } from 'lucide-react';
import AuthLayout from '../../../app/layouts/AuthLayout.jsx';
import Field from '../../../components/forms/Field.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { ALGIERS_PLACES } from '../../../constants/algiersPlaces.js';
import { ALL_ROLES, ROLES, isWorkerRole } from '../../../constants/roles.js';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import AuthSideBanner from '../components/AuthSideBanner.jsx';
import { authService } from '../services/authService.js';

export default function SignupPage() {
  const { role, setRole, setUserProfile, setIsAuthenticated } = useAuth();
  const { createPro } = useAppData();
  const { go, navigateByRole } = useNavigation();
  const { notify } = useToast();

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    phone: '+213 55 50 00 00 00',
    commune: 'Alger Centre',
    acceptedTerms: true
  });

  const updateForm = (key) => (e) => setForm((v) => ({ ...v, [key]: e.target.value }));

  const handleSignup = async (e) => {
    if (e) e.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.password.trim()) {
      notify('Veuillez remplir tous les champs obligatoires.');
      return;
    }

    const res = await authService.signup({ ...form, selectedRole: role });
    if (isWorkerRole(role)) {
      createPro({
        name: res.name,
        roleLabel: role,
        phone: res.phone,
        email: res.email,
        commune: res.commune || ALGIERS_PLACES[0].name
      });
    }

    setUserProfile((prev) => ({
      ...prev,
      name: res.name,
      email: res.email,
      phone: res.phone || prev.phone
    }));
    setIsAuthenticated(true);
    navigateByRole(role);
    notify(`Bienvenue ${res.name} ! Compte ${role} créé.`);
  };

  return (
    <AuthLayout title="Inscription" backTarget="login">
      <AuthSideBanner />
      <div className="auth-card">
        <div className="eyebrow">NOUVEAU COMPTE</div>
        <h1>Créer un compte</h1>
        <p className="muted">Choisissez votre rôle et complétez vos informations.</p>

        <div className="role-pills four-roles">
          {ALL_ROLES.map((r) => (
            <button
              type="button"
              key={r}
              className={role === r ? 'selected' : ''}
              onClick={() => setRole(r)}
            >
              {r}
            </button>
          ))}
        </div>

        <form onSubmit={handleSignup}>
          <Field
            label="NOM COMPLET"
            placeholder="Ex: Ahmad Benali"
            value={form.name}
            onChange={updateForm('name')}
          />
          <Field
            label="NUMÉRO DE TÉLÉPHONE"
            placeholder="+213 55 50 00 00 00"
            value={form.phone}
            onChange={updateForm('phone')}
          />
          <Field
            label="ADRESSE EMAIL"
            placeholder="ahmad@example.com"
            type="email"
            value={form.email}
            onChange={updateForm('email')}
          />
          <Field
            label="MOT DE PASSE"
            placeholder="••••••••••••"
            type="password"
            value={form.password}
            onChange={updateForm('password')}
          />
          {isWorkerRole(role) && (
            <label className="field">
              <span>COMMUNE D’INTERVENTION (ALGER)</span>
              <select className="field-select" value={form.commune} onChange={updateForm('commune')}>
                {ALGIERS_PLACES.map((pl) => (
                  <option key={pl.name} value={pl.name}>
                    {pl.name}
                  </option>
                ))}
              </select>
              <small className="field-hint">
                Votre profil apparaîtra dans la liste des {role === ROLES.MECHANIC ? 'mécaniciens' : 'dépanneurs'} et sur la carte.
              </small>
            </label>
          )}
          <label className="terms-check">
            <input
              type="checkbox"
              checked={form.acceptedTerms}
              onChange={(e) => setForm((v) => ({ ...v, acceptedTerms: e.target.checked }))}
            />
            <span>J'accepte les conditions d'utilisation et la politique de confidentialité.</span>
          </label>
          <PrimaryButton type="submit">
            Créer le compte <ArrowRight size={17} />
          </PrimaryButton>
        </form>

        <p className="center muted">
          Déjà inscrit ?{' '}
          <button type="button" className="text-link" onClick={() => go('login')}>
            Se connecter
          </button>
        </p>
      </div>
    </AuthLayout>
  );
}
