import React, { createContext, useContext, useMemo, useState } from 'react';
import { ROLES } from '../constants/roles.js';
import { DEFAULT_USER_AVATAR } from '../services/api/mockData.js';
import { storageService } from '../services/storage/storageService.js';
import { getFirstName, getInitials } from '../utils/formatters.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const saved = useMemo(() => storageService.loadAppState(), []);

  const [role, setRole] = useState(saved.role || ROLES.DRIVER);
  const [authTokens, setAuthTokensState] = useState(() => storageService.getAuthTokens());
  const [isAuthenticated, setIsAuthenticated] = useState(true); // mode démo tant que le backend JWT n'est pas connecté

  const [userProfile, setUserProfile] = useState(
    saved.userProfile || {
      name: 'Utilisateur Dépanne Go',
      email: 'client@depannego.dz',
      phone: '+213 55 50 00 00 00',
      vehicle: 'Renault Clio · 2018 · 00123-118-35',
      avatar: DEFAULT_USER_AVATAR,
      notificationsEnabled: true
    }
  );

  const [adminProfile, setAdminProfile] = useState(
    saved.adminProfile || {
      name: 'Administrateur Général',
      email: 'admin@depannego.dz',
      phone: '+213 21 00 00 00'
    }
  );

  const setTokens = (tokens) => {
    setAuthTokensState(tokens);
    storageService.setAuthTokens(tokens);
  };

  const logout = () => {
    setTokens(null);
    setIsAuthenticated(false);
  };

  const firstName = useMemo(() => getFirstName(userProfile.name), [userProfile.name]);
  const userInitials = useMemo(() => getInitials(userProfile.name), [userProfile.name]);

  return (
    <AuthContext.Provider
      value={{
        role,
        setRole,
        isAuthenticated,
        setIsAuthenticated,
        authTokens,
        setTokens,
        logout,
        userProfile,
        setUserProfile,
        adminProfile,
        setAdminProfile,
        firstName,
        userInitials
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
