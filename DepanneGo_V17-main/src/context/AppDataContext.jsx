import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { ALGIERS_PLACES } from '../constants/algiersPlaces.js';
import {
  DEPANNAGE_PROVIDERS,
  INITIAL_EMPLOYEES,
  INITIAL_WORKER_REQUESTS,
  MECHANIC_PROVIDERS
} from '../services/api/mockData.js';
import { storageService } from '../services/storage/storageService.js';
import { getInitials } from '../utils/formatters.js';
import { useAuth } from './AuthContext.jsx';
import { useToast } from './ToastContext.jsx';

const AppDataContext = createContext(null);

export function AppDataProvider({ children }) {
  const { role, userProfile, adminProfile } = useAuth();
  const { notify } = useToast();
  const saved = useMemo(() => storageService.loadAppState(), []);

  const [driverLocation, setDriverLocation] = useState(saved.driverLocation || null);
  const driverCenter = driverLocation?.coords || null;
  const driverLabel = driverLocation?.name || '';

  const [customPros, setCustomPros] = useState(saved.customPros || []);
  const allDepanneurs = useMemo(
    () => [...DEPANNAGE_PROVIDERS, ...customPros.filter((p) => p.type === 'depanneur')],
    [customPros]
  );
  const allMechanics = useMemo(
    () => [...MECHANIC_PROVIDERS, ...customPros.filter((p) => p.type === 'mecanicien')],
    [customPros]
  );
  const allProviders = useMemo(() => [...allDepanneurs, ...allMechanics], [allDepanneurs, allMechanics]);

  const [selectedProvider, setSelectedProvider] = useState(
    DEPANNAGE_PROVIDERS.find((p) => p.id === 'dep-2') || DEPANNAGE_PROVIDERS[0]
  );
  const [favorites, setFavorites] = useState(saved.favorites || ['dep-1', 'mec-1']);

  const [problem, setProblem] = useState('Batterie');
  const [vehicleInput, setVehicleInput] = useState('Renault Clio · 2018 · 00123-118-35');
  const [issueDescription, setIssueDescription] = useState(
    'La voiture ne démarre plus, le tableau de bord clignote puis s’éteint.'
  );
  const [trackingStep, setTrackingStep] = useState(2);
  const [activeRequestId, setActiveRequestId] = useState('#DG-0142');
  const [liveCountdownSec, setLiveCountdownSec] = useState(342);

  const [historyList, setHistoryList] = useState(
    saved.historyList || [
      { id: 'DG-0142', title: 'Dépannage batterie · Renault Clio', date: '03 décembre 2026', status: 'En cours', price: '1 500 DA' },
      { id: 'DG-0139', title: 'Pneu crevé · Peugeot 208', date: '28 novembre 2026', status: 'Terminée', price: '1 200 DA' },
      { id: 'DG-0134', title: 'Diagnostic moteur · Dacia Logan', date: '19 novembre 2026', status: 'Terminée', price: '1 800 DA' }
    ]
  );

  const [messages, setMessages] = useState([]);
  const [workerRequests, setWorkerRequests] = useState(saved.workerRequests || INITIAL_WORKER_REQUESTS);
  const [workerOnline, setWorkerOnline] = useState(true);

  const [employees, setEmployees] = useState(saved.employees || INITIAL_EMPLOYEES);
  const [selectedEmployeeId, setSelectedEmployeeId] = useState('emp-5');

  const selectedEmployee = useMemo(
    () => employees.find((e) => e.id === selectedEmployeeId) || employees[0],
    [employees, selectedEmployeeId]
  );

  useEffect(() => {
    storageService.saveAppState({
      role,
      userProfile,
      favorites,
      historyList,
      messages,
      workerRequests,
      employees,
      adminProfile,
      driverLocation,
      customPros
    });
  }, [role, userProfile, favorites, historyList, messages, workerRequests, employees, adminProfile, driverLocation, customPros]);

  const toggleFavorite = (id) => {
    setFavorites((prev) => {
      const exists = prev.includes(id);
      notify(exists ? 'Retiré des favoris' : 'Ajouté aux favoris');
      return exists ? prev.filter((x) => x !== id) : [...prev, id];
    });
  };

  // Crée un dépanneur / mécanicien visible côté conducteur et côté admin.
  const createPro = ({ name, roleLabel, phone, email, commune }) => {
    const isMeca = roleLabel === 'Mécanicien';
    const place = ALGIERS_PLACES.find((pl) => pl.name === commune) || ALGIERS_PLACES[0];
    const id = `pro-${Date.now()}`;
    const initials = getInitials(name);
    const cleanPhone = (phone || '').replace(/\s+/g, '');

    const provider = {
      id,
      type: isMeca ? 'mecanicien' : 'depanneur',
      name: name.trim(),
      job: isMeca ? 'Mécanicien · Nouveau sur Dépanne Go' : 'Dépanneur · Nouveau sur Dépanne Go',
      vehicle: isMeca ? 'Atelier mobile' : 'Dépanneuse plateau',
      license: isMeca ? 'CERTIF: en cours' : 'LICENSE: en cours',
      city: `${place.name}, Alger`,
      address: `${place.name}, Alger`,
      distance: '—',
      eta: '15 min',
      rating: '5.0',
      reviewsCount: 0,
      price: isMeca ? '1 200 DA' : '1 500 DA',
      phone: cleanPhone || '+213000000000',
      phoneDisplay: phone || 'Non renseigné',
      available: true,
      initials: initials || 'DG',
      photo: null,
      coords: [place.coords[0] + (Math.random() - 0.5) * 0.008, place.coords[1] + (Math.random() - 0.5) * 0.008],
      services: isMeca
        ? ['Diagnostic', 'Batterie', 'Réparation sur place']
        : ['Remorquage', 'Dépannage batterie', 'Assistance 24h/24'],
      bio: `Professionnel inscrit sur Dépanne Go, basé à ${place.name}.`,
      isNew: true
    };

    setCustomPros((list) => [...list, provider]);
    setEmployees((list) => [
      ...list,
      {
        id: `emp-${id}`,
        providerId: id,
        name: provider.name,
        role: roleLabel,
        email: email || '',
        phone: phone || '',
        photo: null,
        initials: provider.initials,
        status: 'Actif',
        weeklyHours: '0 hrs',
        annualHours: '0 hrs',
        rating: '5.0',
        interventions: 0,
        schedule: []
      }
    ]);
    return provider;
  };

  return (
    <AppDataContext.Provider
      value={{
        driverLocation,
        setDriverLocation,
        driverCenter,
        driverLabel,
        customPros,
        setCustomPros,
        allDepanneurs,
        allMechanics,
        allProviders,
        selectedProvider,
        setSelectedProvider,
        favorites,
        toggleFavorite,
        problem,
        setProblem,
        vehicleInput,
        setVehicleInput,
        issueDescription,
        setIssueDescription,
        trackingStep,
        setTrackingStep,
        activeRequestId,
        setActiveRequestId,
        liveCountdownSec,
        setLiveCountdownSec,
        historyList,
        setHistoryList,
        messages,
        setMessages,
        workerRequests,
        setWorkerRequests,
        workerOnline,
        setWorkerOnline,
        employees,
        setEmployees,
        selectedEmployeeId,
        setSelectedEmployeeId,
        selectedEmployee,
        createPro
      }}
    >
      {children}
    </AppDataContext.Provider>
  );
}

export function useAppData() {
  const ctx = useContext(AppDataContext);
  if (!ctx) throw new Error('useAppData must be used within AppDataProvider');
  return ctx;
}
