import React, { useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';

export default function Field({ label, placeholder, type = 'text', value, onChange }) {
  const [showPwd, setShowPwd] = useState(false);
  const isPassword = type === 'password';

  return (
    <label className="field">
      <span>{label}</span>
      <div className="field-input-wrap">
        <input
          type={isPassword && showPwd ? 'text' : type}
          placeholder={placeholder}
          value={value}
          onChange={onChange}
        />
        {isPassword && (
          <button
            type="button"
            className="pwd-toggle"
            onClick={() => setShowPwd((v) => !v)}
            aria-label="Afficher ou masquer le mot de passe"
          >
            {showPwd ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        )}
      </div>
    </label>
  );
}
