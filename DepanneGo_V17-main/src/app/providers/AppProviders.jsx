import React from 'react';
import { ToastProvider } from '../../context/ToastContext.jsx';
import { AuthProvider } from '../../context/AuthContext.jsx';
import { NavigationProvider } from '../../context/NavigationContext.jsx';
import { AppDataProvider } from '../../context/AppDataContext.jsx';

export default function AppProviders({ children }) {
  return (
    <ToastProvider>
      <AuthProvider>
        <NavigationProvider>
          <AppDataProvider>{children}</AppDataProvider>
        </NavigationProvider>
      </AuthProvider>
    </ToastProvider>
  );
}
