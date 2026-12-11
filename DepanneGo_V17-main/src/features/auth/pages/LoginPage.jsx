import React, { useState } from 'react';
import { ArrowRight } from 'lucide-react';
import AuthLayout from '../../../app/layouts/AuthLayout.jsx';
import Field from '../../../components/forms/Field.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { ALL_ROLES } from '../../../constants/roles.js';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import AuthSideBanner from '../components/AuthSideBanner.jsx';
import { authService } from '../services/authService.js';

export default function LoginPage() {
  const { role, setRole, applyAuthenticatedUser } = useAuth();
  const { go, navigateByRole } = useNavigation();
  const { notify } = useToast();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleLogin = async (e) => {
    if (e) e.preventDefault();
    if (!email.trim() || !password) {
      notify('Veuillez saisir votre email et votre mot de passe.');
      return;
    }

    setSubmitting(true);
    try {
      const res = await authService.login({ email, password });
      applyAuthenticatedUser(res.user, res.tokens);
      navigateByRole(res.role);
      notify(`Bienvenue sur Dépanne Go (${res.role})`);
    } catch (error) {
      notify(error?.message || 'Identifiants invalides.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout title="Connexion" backTarget="onboarding">
      <AuthSideBanner />
      <div className="auth-card">
        <div className="eyebrow">SYSTEM READY · V4.0.2 STABLE</div>
        <h1>Bienvenue</h1>
        <p className="muted">Accédez à votre assistant routier selon votre profil.</p>

        <div className="role-selector-block">
          <span className="field-label-small">SÉLECTIONNEZ VOTRE ESPACE</span>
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
        </div>

        <form onSubmit={handleLogin}>
          <Field
            label="ADRESSE EMAIL"
            placeholder="name@luxury-auto.com"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <Field
            label="MOT DE PASSE"
            placeholder="••••••••"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <button
            type="button"
            className="text-link right"
            onClick={() => notify('Veuillez contacter le support pour réinitialiser votre mot de passe.')}
          >
            OUBLIÉ ?
          </button>
          <PrimaryButton type="submit" disabled={submitting}>
            {submitting ? 'Connexion...' : `Connecter (${role})`} <ArrowRight size={17} />
          </PrimaryButton>
        </form>

        <p className="center muted auth-signup-line">
          Vous découvrez Dépanne Go ?{' '}
          <button type="button" className="text-link" onClick={() => go('signup')}>
            Créer un compte
          </button>
        </p>
      </div>
    </AuthLayout>
  );
}
