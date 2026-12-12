import React from 'react';
import { ROLES } from '../../constants/roles.js';
import { useAuth } from '../../context/AuthContext.jsx';
import { useNavigation } from '../../context/NavigationContext.jsx';

import SplashPage from '../../features/auth/pages/SplashPage.jsx';
import OnboardingPage from '../../features/auth/pages/OnboardingPage.jsx';
import LoginPage from '../../features/auth/pages/LoginPage.jsx';
import SignupPage from '../../features/auth/pages/SignupPage.jsx';

import DriverHomePage from '../../features/driver/pages/DriverHomePage.jsx';
import GpsMapPage from '../../features/driver/pages/GpsMapPage.jsx';
import ProvidersListPage from '../../features/driver/pages/ProvidersListPage.jsx';
import MechanicsListPage from '../../features/driver/pages/MechanicsListPage.jsx';
import ProviderDetailPage from '../../features/driver/pages/ProviderDetailPage.jsx';
import LiveTrackingPage from '../../features/driver/pages/LiveTrackingPage.jsx';
import ProviderCallPage from '../../features/driver/pages/ProviderCallPage.jsx';
import RequestPage from '../../features/driver/pages/RequestPage.jsx';
import RequestConfirmPage from '../../features/driver/pages/RequestConfirmPage.jsx';
import TrackingPage from '../../features/driver/pages/TrackingPage.jsx';
import ChatPage from '../../features/driver/pages/ChatPage.jsx';
import RatingPage from '../../features/driver/pages/RatingPage.jsx';
import DriverProfilePage from '../../features/driver/pages/DriverProfilePage.jsx';
import DriverHistoryPage from '../../features/driver/pages/DriverHistoryPage.jsx';
import FavoritesPage from '../../features/driver/pages/FavoritesPage.jsx';
import SettingsSubPage from '../../features/driver/pages/SettingsSubPage.jsx';

import DepanneurHomePage from '../../features/depanneur/pages/DepanneurHomePage.jsx';
import DepanneurRequestsPage from '../../features/depanneur/pages/DepanneurRequestsPage.jsx';
import DepanneurHistoryPage from '../../features/depanneur/pages/DepanneurHistoryPage.jsx';
import DepanneurProfilePage from '../../features/depanneur/pages/DepanneurProfilePage.jsx';

import MechanicHomePage from '../../features/mechanic/pages/MechanicHomePage.jsx';
import MechanicRequestsPage from '../../features/mechanic/pages/MechanicRequestsPage.jsx';
import MechanicHistoryPage from '../../features/mechanic/pages/MechanicHistoryPage.jsx';
import MechanicProfilePage from '../../features/mechanic/pages/MechanicProfilePage.jsx';

import AdminDashboardPage from '../../features/admin/pages/AdminDashboardPage.jsx';
import AdminEmployeesPage from '../../features/admin/pages/AdminEmployeesPage.jsx';
import AdminEmployeeDetailPage from '../../features/admin/pages/AdminEmployeeDetailPage.jsx';
import AdminPerformancePage from '../../features/admin/pages/AdminPerformancePage.jsx';
import AdminEmployeeAddPage from '../../features/admin/pages/AdminEmployeeAddPage.jsx';
import AdminEmployeeEditPage from '../../features/admin/pages/AdminEmployeeEditPage.jsx';
import AdminHistoryPage from '../../features/admin/pages/AdminHistoryPage.jsx';
import AdminProfilePage from '../../features/admin/pages/AdminProfilePage.jsx';
import AdminServicesPage from '../../features/admin/pages/AdminServicesPage.jsx';

import ProfileEditPage from '../../features/shared/ProfileEditPage.jsx';
import NotificationsPage from '../../features/shared/NotificationsPage.jsx';

import RouteGuard from './RouteGuard.jsx';

export default function AppRouter() {
  const { screen } = useNavigation();
  const { role } = useAuth();
  const isMechanic = role === ROLES.MECHANIC;

  const renderScreen = () => {
    switch (screen) {
      // Auth & Intro
      case 'splash':
        return <SplashPage />;
      case 'onboarding':
        return <OnboardingPage />;
      case 'login':
        return <LoginPage />;
      case 'signup':
        return <SignupPage />;

      // Driver (Conducteur)
      case 'home':
        return <DriverHomePage />;
      case 'gps-map-only':
        return <GpsMapPage />;
      case 'providers':
        return <ProvidersListPage />;
      case 'mechanics':
        return <MechanicsListPage />;
      case 'provider-detail':
        return <ProviderDetailPage />;
      case 'depanneur-live-tracking':
        return <LiveTrackingPage />;
      case 'provider-call':
        return <ProviderCallPage />;
      case 'request':
        return <RequestPage />;
      case 'request-confirm':
        return <RequestConfirmPage />;
      case 'tracking':
        return <TrackingPage />;
      case 'chat':
        return <ChatPage />;
      case 'rating':
        return <RatingPage />;
      case 'profile':
        return <DriverProfilePage />;
      case 'history':
        return <DriverHistoryPage />;
      case 'favorites':
        return <FavoritesPage />;
      case 'payments':
      case 'privacy':
      case 'help':
        return <SettingsSubPage type={screen} />;

      // Shared authenticated
      case 'profile-edit':
        return <ProfileEditPage />;
      case 'notifications':
        return <NotificationsPage />;

      // Worker (Dépanneur & Mécanicien — modules indépendants)
      case 'worker-home':
        return isMechanic ? <MechanicHomePage /> : <DepanneurHomePage />;
      case 'worker-requests':
        return isMechanic ? <MechanicRequestsPage /> : <DepanneurRequestsPage />;
      case 'worker-history':
        return isMechanic ? <MechanicHistoryPage /> : <DepanneurHistoryPage />;
      case 'worker-profile':
        return isMechanic ? <MechanicProfilePage /> : <DepanneurProfilePage />;

      // Admin
      case 'admin-dashboard':
        return <AdminDashboardPage />;
      case 'admin-employees':
        return <AdminEmployeesPage />;
      case 'admin-search':
        return <AdminEmployeesPage isSearchMode />;
      case 'admin-employee-detail':
        return <AdminEmployeeDetailPage />;
      case 'admin-performance':
        return <AdminPerformancePage />;
      case 'admin-employee-add':
        return <AdminEmployeeAddPage />;
      case 'admin-employee-edit':
        return <AdminEmployeeEditPage />;
      case 'admin-services':
        return <AdminServicesPage />;
      case 'admin-history':
        return <AdminHistoryPage />;
      case 'admin-profile':
        return <AdminProfilePage />;

      default:
        return <DriverHomePage />;
    }
  };

  return <RouteGuard>{renderScreen()}</RouteGuard>;
}
