import React, { useState } from 'react';
import { PORTRAITS } from '../../constants/photos.js';

export default function Avatar({ src, initials = 'ZN', large = false, xl = false }) {
  const sizeClass = xl ? 'avatar-xl' : large ? 'avatar-lg' : '';
  const [failed, setFailed] = useState(false);
  const real = PORTRAITS.get(src);

  if (src) {
    return (
      <div className={`avatar ${sizeClass}`}>
        <img
          src={real && !failed ? real : src}
          alt={initials}
          loading="lazy"
          onError={() => setFailed(true)}
        />
      </div>
    );
  }

  return <div className={`avatar ${sizeClass}`}>{initials}</div>;
}
