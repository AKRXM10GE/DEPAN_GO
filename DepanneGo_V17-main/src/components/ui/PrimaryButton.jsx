import React from 'react';

export default function PrimaryButton({
  children,
  onClick,
  outline = false,
  red = false,
  disabled = false,
  type = 'button'
}) {
  return (
    <button
      type={type}
      disabled={disabled}
      className={`btn ${outline ? 'btn-outline' : ''} ${red ? 'btn-red' : ''}`}
      onClick={onClick}
    >
      {children}
    </button>
  );
}
