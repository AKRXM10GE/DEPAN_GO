import React from 'react';
import Photo from '../../../components/common/Photo.jsx';
import { SCENES } from '../../../constants/photos.js';

export default function AuthSideBanner() {
  return (
    <div className="auth-side">
      <Photo className="auth-side-photo" src={SCENES.towLogin} />
      <div className="auth-side-copy">
        <b>Assistance routière 24h/24</b>
        <span>Dépanneurs et mécaniciens vérifiés, suivis en temps réel sur la carte.</span>
      </div>
    </div>
  );
}
