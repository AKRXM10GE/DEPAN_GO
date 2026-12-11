import React, { useEffect } from 'react';
import { CarFront } from 'lucide-react';
import { useNavigation } from '../../../context/NavigationContext.jsx';

export default function SplashPage() {
  const { setScreen } = useNavigation();

  useEffect(() => {
    const t = setTimeout(() => setScreen('onboarding'), 1600);
    return () => clearTimeout(t);
  }, [setScreen]);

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
