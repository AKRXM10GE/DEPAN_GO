import React from 'react';
import { useNavigation } from '../context/NavigationContext.jsx';
import AppLayout from './layouts/AppLayout.jsx';
import AppProviders from './providers/AppProviders.jsx';
import AppRouter from './routes/AppRouter.jsx';
import { isPublicRoute } from './routes/routeConfig.js';

function AppShell() {
  const { screen } = useNavigation();
  const isAuthOrIntro = isPublicRoute(screen);

  return (
    <AppLayout isAuthOrIntro={isAuthOrIntro}>
      <AppRouter />
    </AppLayout>
  );
}

export default function App() {
  return (
    <AppProviders>
      <AppShell />
    </AppProviders>
  );
}
