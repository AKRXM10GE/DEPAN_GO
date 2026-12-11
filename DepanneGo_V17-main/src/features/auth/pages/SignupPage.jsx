import React, { useState } from 'react';
import { ArrowRight } from 'lucide-react';
import AuthLayout from '../../../app/layouts/AuthLayout.jsx';
import Field from '../../../components/forms/Field.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { ALGIERS_PLACES } from '../../../constants/algiersPlaces.js';
import { PUBLIC_SIGNUP_ROLES, ROLES, isWorkerRole } from '../../../constants/roles.js';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import AuthSideBanner from '../components/AuthSideBanner.jsx';
import { authService } from '../services/authService.js';

export default function SignupPage() {
  const { role, setRole, applyAuthenticatedUser } = useAuth();
  const { go, navigateByRole } = useNavigation();
  const { notify } = useToast();

  const selectedSignupRole = PUBLIC_SIGNUP_ROLES.includes(role) ? role : ROLES.DRIVER;

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    passwordConfirm: '',
    phone: '+213 55 50 00 00 00',
    commune: 'Alger Centre',
    acceptedTerms: true
  });
  const [submitting, setSubmitting] = useState(false);

  const updateForm = (key) => (e) => setForm((v) => ({ ...v, [key]: e.target.value }));

  const handleSignup = async (e) => {
    if (e) e.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.password) {
      notify('Veuillez remplir tous les champs obligatoires.');
      return;
    }
    if (form.password !== form.passwordConfirm) {
      notify('Les mots de passe ne correspondent pas.');
      return;
    }
    if (!form.acceptedTerms) {
      notify("Veuillez accepter les conditions d'utilisation.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await authService.signup({
        name: form.name,
        email: form.email,
        password: form.password,
        passwordConfirm: form.passwordConfirm,
        phone: form.phone,
        selectedRole: selectedSignupRole
      });
      applyAuthenticatedUser(res.user, res.tokens);
      navigateByRole(res.role);
      notify(`Bienvenue ${res.user?.full_name || form.name} ! Compte ${res.role} créé.`);
    } catch (error) {
      notify(error?.message || "Impossible de créer le compte.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout title="Inscription" backTarget="login">
      <AuthSideBanner />
      <div className="auth-card">
        <div className="eyebrow">NOUVEAU COMPTE</div>
        <h1>Créer un compte</h1>
        <p className="muted">Choisissez votre rôle et complétez vos informations.</p>

        <div className="role-pills">
          {PUBLIC_SIGNUP_ROLES.map((r) => (
            <button
              type="button"
              key={r}
              className={selectedSignupRole === r ? 'selected' : ''}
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
          <Field
            label="CONFIRMER LE MOT DE PASSE"
            placeholder="••••••••••••"
            type="password"
            value={form.passwordConfirm}
            onChange={updateForm('passwordConfirm')}
          />
          {isWorkerRole(selectedSignupRole) && (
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
                Votre profil sera créé en attente de validation par un administrateur.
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
          <PrimaryButton type="submit" disabled={submitting}>
            {submitting ? 'Création...' : 'Créer le compte'} <ArrowRight size={17} />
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
