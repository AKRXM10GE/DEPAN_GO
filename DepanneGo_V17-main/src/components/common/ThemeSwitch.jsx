import React from 'react';
import { Moon, Sun } from 'lucide-react';

export default function ThemeSwitch() {
  const isLight = typeof window !== 'undefined' && window.location.pathname.startsWith('/v2');
  return (
    <nav className="theme-switch" aria-label="Choix du thème">
      <a href="/v1" className={!isLight ? 'on' : ''} title="Thème sombre">
        <Moon size={14} /> <span>Sombre</span>
      </a>
      <a href="/v2" className={isLight ? 'on' : ''} title="Thème clair">
        <Sun size={14} /> <span>Clair</span>
      </a>
    </nav>
  );
}
