import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { ROLES, toFrontendRole } from '../constants/roles.js';
import { authService } from '../features/auth/services/authService.js';
import { apiClient } from '../services/api/apiClient.js';
import { DEFAULT_USER_AVATAR } from '../services/api/mockData.js';
import { storageService } from '../services/storage/storageService.js';
import { getFirstName, getInitials } from '../utils/formatters.js';

const EMPTY_USER_PROFILE = {
  id: null,
  name: '',
  email: '',
  phone: '',
  vehicle: '',
  avatar: DEFAULT_USER_AVATAR,
  notificationsEnabled: true
};

const EMPTY_ADMIN_PROFILE = {
  id: null,
  name: '',
  email: '',
  phone: ''
};

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [role, setRole] = useState(ROLES.DRIVER);
  const [authTokens, setAuthTokensState] = useState(() => storageService.getAuthTokens());
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isHydratingAuth, setIsHydratingAuth] = useState(() => {
    const tokens = storageService.getAuthTokens();
    return Boolean(tokens?.access || tokens?.refresh);
  });

  const [userProfile, setUserProfile] = useState(EMPTY_USER_PROFILE);
  const [adminProfile, setAdminProfile] = useState(EMPTY_ADMIN_PROFILE);

  const setTokens = useCallback((tokens) => {
    setAuthTokensState(tokens);
    storageService.setAuthTokens(tokens);
  }, []);

  const resetAuthState = useCallback(() => {
    setAuthTokensState(null);
    setIsAuthenticated(false);
    setRole(ROLES.DRIVER);
    setUserProfile(EMPTY_USER_PROFILE);
    setAdminProfile(EMPTY_ADMIN_PROFILE);
  }, []);

  const applyAuthenticatedUser = useCallback((user, tokens = null) => {
    if (!user) return;
    const frontendRole = toFrontendRole(user.role);
    setRole(frontendRole);
    setIsAuthenticated(true);

    if (tokens) {
      setAuthTokensState(tokens);
    } else {
      setAuthTokensState(storageService.getAuthTokens());
    }

    setUserProfile((prev) => ({
      ...prev,
      id: user.id || prev.id,
      name: user.full_name || '',
      email: user.email || '',
      phone: user.phone || '',
      avatar: user.avatar || DEFAULT_USER_AVATAR
    }));

    if (frontendRole === ROLES.ADMIN) {
      setAdminProfile({
        id: user.id || null,
        name: user.full_name || '',
        email: user.email || '',
        phone: user.phone || ''
      });
    }
  }, []);

  useEffect(() => {
    apiClient.setAuthFailureHandler(() => {
      resetAuthState();
    });
    return () => apiClient.setAuthFailureHandler(null);
  }, [resetAuthState]);

  useEffect(() => {
    let active = true;
    const tokens = storageService.getAuthTokens();

    if (!tokens?.access && !tokens?.refresh) {
      setIsHydratingAuth(false);
      return undefined;
    }

    (async () => {
      try {
        const { user } = await authService.getMe();
        if (active) {
          applyAuthenticatedUser(user, storageService.getAuthTokens());
        }
      } catch {
        storageService.clearSession();
        if (active) {
          resetAuthState();
        }
      } finally {
        if (active) {
          setIsHydratingAuth(false);
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [applyAuthenticatedUser, resetAuthState]);

  const logout = useCallback(async () => {
    await authService.logout();
    resetAuthState();
  }, [resetAuthState]);

  const firstName = useMemo(() => getFirstName(userProfile.name || 'Utilisateur'), [userProfile.name]);
  const userInitials = useMemo(() => getInitials(userProfile.name || 'U'), [userProfile.name]);

  return (
    <AuthContext.Provider
      value={{
        role,
        setRole,
        isAuthenticated,
        isHydratingAuth,
        setIsAuthenticated,
        authTokens,
        setTokens,
        applyAuthenticatedUser,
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
