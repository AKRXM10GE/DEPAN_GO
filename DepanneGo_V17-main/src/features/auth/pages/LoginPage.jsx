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
  const { role, setRole, setUserProfile, setIsAuthenticated } = useAuth();
  const { go, navigateByRole } = useNavigation();
  const { notify } = useToast();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const handleLogin = async (e) => {
    if (e) e.preventDefault();
    const res = await authService.login({ email, password, selectedRole: role });
    setRole(res.role);
    setIsAuthenticated(true);

    if (res.name) {
      setUserProfile((prev) => ({
        ...prev,
        name: res.name,
        email: res.email || prev.email
      }));
    }

    navigateByRole(res.role);
    notify(`Bienvenue sur Dépanne Go (${res.role})`);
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
            onClick={() => notify('Un lien de réinitialisation a été envoyé sur votre email.')}
          >
            OUBLIÉ ?
          </button>
          <PrimaryButton type="submit">
            Connecter ({role}) <ArrowRight size={17} />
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
