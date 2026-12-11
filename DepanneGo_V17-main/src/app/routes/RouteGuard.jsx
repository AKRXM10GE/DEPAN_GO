import React, { useEffect } from 'react';
import { useAuth } from '../../context/AuthContext.jsx';
import { useNavigation } from '../../context/NavigationContext.jsx';
import { getDefaultRouteForRole, isPublicRoute, isRouteAuthorized } from './routeConfig.js';

export default function RouteGuard({ children }) {
  const { role, isAuthenticated, isHydratingAuth } = useAuth();
  const { screen, setScreen } = useNavigation();

  const publicRoute = isPublicRoute(screen);
  const authorized = isRouteAuthorized(screen, role);

  useEffect(() => {
    if (isHydratingAuth) return;
    if (!publicRoute && !isAuthenticated) {
      setScreen('login');
      return;
    }
    if (!authorized) {
      setScreen(getDefaultRouteForRole(role));
    }
  }, [isHydratingAuth, publicRoute, isAuthenticated, authorized, role, setScreen]);

  if (isHydratingAuth && screen !== 'splash') return null;
  if (!publicRoute && !isAuthenticated) return null;
  if (!authorized) return null;

  return children;
}
