import React, { useState } from 'react';

export default function Photo({ src, alt = '', className = '' }) {
  const [state, setState] = useState('loading');
  return (
    <div className={`photo ${className} photo-${state}`}>
      {state !== 'error' && (
        <img
          src={src}
          alt={alt}
          loading="lazy"
          onLoad={() => setState('ok')}
          onError={() => setState('error')}
        />
      )}
    </div>
  );
}
