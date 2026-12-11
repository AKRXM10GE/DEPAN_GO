import React, { useEffect } from 'react';
import { CarFront } from 'lucide-react';
import { getDefaultRouteForRole } from '../../../app/routes/routeConfig.js';
import { useAuth } from '../../../context/AuthContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';

export default function SplashPage() {
  const { isAuthenticated, isHydratingAuth, role } = useAuth();
  const { setScreen } = useNavigation();

  useEffect(() => {
    if (isHydratingAuth) return undefined;
    const t = setTimeout(() => {
      setScreen(isAuthenticated ? getDefaultRouteForRole(role) : 'onboarding');
    }, 1200);
    return () => clearTimeout(t);
  }, [isHydratingAuth, isAuthenticated, role, setScreen]);

  return (
    <div className="splash">
      <div className="splash-mark">
        <CarFront size={34} />
      </div>
      <h1 className="splash-word">
        Dépanne <span>Go</span>
      </h1>
      <p>INTELLIGENCE ROUTIÈRE HAUT DE GAMME</p>
      <div className="loading-line">
        <i />
      </div>
      <small>SYNCHRONISATION DE LA NAVIGATION PAR SATELLITE</small>
    </div>
  );
}
