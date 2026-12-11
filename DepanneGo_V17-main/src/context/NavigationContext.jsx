import React, { createContext, useCallback, useContext, useState } from 'react';
import { getDefaultRouteForRole } from '../app/routes/routeConfig.js';

const NavigationContext = createContext(null);

export function NavigationProvider({ children }) {
  const [screen, setScreen] = useState('splash');
  const [navHistory, setNavHistory] = useState([]);
  const [menuOpen, setMenuOpen] = useState(false);

  const go = useCallback(
    (target) => {
      setNavHistory((prev) => (screen && screen !== target ? [...prev, screen] : prev));
      setScreen(target);
      setMenuOpen(false);
    },
    [screen]
  );

  const goBack = useCallback((fallback = 'home') => {
    setNavHistory((prev) => {
      if (prev.length === 0) {
        setScreen(fallback);
        return [];
      }
      const copy = [...prev];
      const last = copy.pop();
      setScreen(last || fallback);
      return copy;
    });
    setMenuOpen(false);
  }, []);

  const navigateByRole = useCallback(
    (targetRole) => {
      go(getDefaultRouteForRole(targetRole));
    },
    [go]
  );

  return (
    <NavigationContext.Provider
      value={{
        screen,
        setScreen,
        navHistory,
        menuOpen,
        setMenuOpen,
        go,
        goBack,
        navigateByRole
      }}
    >
      {children}
    </NavigationContext.Provider>
  );
}

export function useNavigation() {
  const ctx = useContext(NavigationContext);
  if (!ctx) throw new Error('useNavigation must be used within NavigationProvider');
  return ctx;
}
