import {
  BarChart3,
  CalendarDays,
  ClipboardList,
  Heart,
  Home,
  MessageCircle,
  Navigation,
  Search,
  Settings,
  Truck,
  UserRound,
  Users,
  Wrench
} from 'lucide-react';
import { ROLES, isWorkerRole } from './roles.js';

export const getNavItemsByRole = (role) => {
  if (role === ROLES.ADMIN) {
    return [
      { id: 'admin-dashboard', label: 'Tableau de bord', icon: BarChart3 },
      { id: 'admin-employees', label: 'Employés', icon: Users },
      { id: 'admin-services', label: 'Catalogue', icon: Wrench },
      { id: 'admin-search', label: 'Recherche', icon: Search },
      { id: 'admin-history', label: 'Historique', icon: ClipboardList },
      { id: 'admin-profile', label: 'Profil Admin', icon: Settings }
    ];
  }

  if (isWorkerRole(role)) {
    return [
      { id: 'worker-home', label: 'Accueil Pro', icon: Home },
      { id: 'worker-requests', label: 'Demandes', icon: ClipboardList },
      { id: 'chat', label: 'Messages', icon: MessageCircle },
      { id: 'worker-history', label: 'Historique', icon: CalendarDays },
      { id: 'worker-profile', label: 'Profil Pro', icon: UserRound }
    ];
  }

  return [
    { id: 'home', label: 'Accueil', icon: Home },
    { id: 'providers', label: 'Dépanneurs', icon: Truck },
    { id: 'mechanics', label: 'Mécaniciens', icon: Wrench },
    { id: 'gps-map-only', label: 'Suivi GPS', icon: Navigation },
    { id: 'favorites', label: 'Favoris', icon: Heart },
    { id: 'profile', label: 'Profil', icon: UserRound }
  ];
};
