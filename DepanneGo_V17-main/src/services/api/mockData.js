import imgZineddine from '../../assets/images/depanneur-zineddine.jpg';
import imgFares from '../../assets/images/depanneur-fares.jpg';
import imgRamzy from '../../assets/images/depanneur-ramzy.jpg';
import imgAbdennour from '../../assets/images/depanneur-abdennour.jpg';
import imgRafik from '../../assets/images/mechanic-rafik.jpg';
import imgTurbo from '../../assets/images/mechanic-turbo.jpg';
import imgYoucef from '../../assets/images/driver-youcef.jpg';
import imgAhmed from '../../assets/images/driver-ahmed.jpg';
import imgAdmin from '../../assets/images/admin-avatar.jpg';

export const DEPANNAGE_PROVIDERS = [
  {
      id: 'dep-2',
      type: 'depanneur',
      name: 'Fares Mécanique',
      job: 'Dépanneur & Assistance routière',
      vehicle: 'Camion Plateau Heavy-Duty',
      license: 'LICENSE: 4410-B',
      city: 'Alger Centre',
      address: 'Rue Didouche Mourad, Alger Centre',
      distance: '3,0 km',
      eta: '12 min',
      rating: '4.7',
      reviewsCount: 96,
      price: '1 800 DA',
      phone: '+213551987654',
      phoneDisplay: '+213 551 98 76 54',
      available: true,
      initials: 'FM',
      photo: imgFares,
      coords: [36.7685, 3.0525],
      services: ['Remorquage urbain', 'Changement de roue', 'Démarrage booster', 'Transport longue distance'],
      bio: 'Intervention rapide en centre-ville et voies rapides avec prise en charge immédiate.'
    },
  {
      id: 'dep-4',
      type: 'depanneur',
      name: 'Abdennour Djemiet',
      job: 'Dépanneur · Assistance poids légers',
      vehicle: 'Plateau Basculant',
      license: 'LICENSE: 3095-C',
      city: 'Hydra, Alger',
      address: 'Place El Qods, Hydra',
      distance: '7,0 km',
      eta: '20 min',
      rating: '4.4',
      reviewsCount: 52,
      price: '1 700 DA',
      phone: '+213770556677',
      phoneDisplay: '+213 770 55 66 77',
      available: false,
      initials: 'AD',
      photo: imgAbdennour,
      coords: [36.7458, 3.0412],
      services: ['Remorquage sous-sol', 'Assistance batterie', 'Treuillage'],
      bio: '�0quipé pour les parkings souterrains et accès étroits sur les hauteurs d�"Alger.'
    },
  {
      id: 'dep-3',
      type: 'depanneur',
      name: 'Ramzy Boukhalfa',
      job: 'Dépanneur · Remorquage express',
      vehicle: 'Dépanneuse Porte-Voiture',
      license: 'LICENSE: 7192-A',
      city: 'Rouiba',
      address: 'Zone Industrielle, Rouiba Alger',
      distance: '12,0 km',
      eta: '25 min',
      rating: '4.5',
      reviewsCount: 64,
      price: '2 000 DA',
      phone: '+213661223344',
      phoneDisplay: '+213 661 22 33 44',
      available: true,
      initials: 'RB',
      photo: imgRamzy,
      coords: [36.7385, 3.2845],
      services: ['Remorquage autoroute', 'Dépannage carburant', 'Ouverture portière'],
      bio: 'Couverture permanente sur l�"axe Rouiba � Réghaïa � Dar El Beïda.'
    },
  {
      id: 'dep-1',
      type: 'depanneur',
      name: 'Zineddine Nabach',
      job: 'Dépanneur professionnel · Silver Flatbed',
      vehicle: 'Silver Flatbed · Dépanneuse hydraulique',
      license: 'LICENSE: 8829-X',
      city: 'Réghaïa, Alger',
      address: 'Centre-ville, Réghaïa, Alger',
      distance: '22,0 km',
      eta: '38 min',
      rating: '4.9',
      reviewsCount: 148,
      price: '1 500 DA',
      phone: '+213550123456',
      phoneDisplay: '+213 550 12 34 56',
      available: true,
      initials: 'ZN',
      photo: imgZineddine,
      coords: [36.7455, 3.3385],
      services: ['Remorquage plateau', 'Dépannage batterie', 'Extraction véhicule', 'Assistance 24h/24'],
      bio: 'Spécialiste du remorquage rapide et sécurisé sur Réghaïa et Alger Est avec équipement plateau moderne.'
    }
];

export const MECHANIC_PROVIDERS = [
  {
      id: 'mec-2',
      type: 'mecanicien',
      name: 'Turbo Expert',
      job: 'Mécanicien · Moteur & Injection',
      vehicle: 'Unité Mobile Mécanique Rapide',
      license: 'CERTIF: MEC-4481',
      city: 'Hydra, Alger',
      address: 'Place El Qods, Hydra, Alger',
      distance: '4,0 km',
      eta: '8 min',
      rating: '4.7',
      reviewsCount: 110,
      price: '1 500 DA',
      phone: '+213554778899',
      phoneDisplay: '+213 554 77 88 99',
      available: true,
      initials: 'TE',
      photo: imgTurbo,
      coords: [36.7375, 3.0530],
      services: ['Réparation moteur', 'Circuit de charge', 'Courroie & refroidissement', 'Diagnostic panne'],
      bio: 'Intervention rapide sur place ou prise en charge complète au garage Turbo Expert.'
    },
  {
      id: 'mec-1',
      type: 'mecanicien',
      name: 'Rafik Diagnostic',
      job: 'Mécanicien · Diagnostic électronique précis',
      vehicle: 'Atelier Mobile OBD2 & Valise Pro',
      license: 'CERTIF: MEC-9021',
      city: 'Alger Centre',
      address: 'Rue Didouche Mourad, Alger Centre',
      distance: '5,0 km',
      eta: '12 min',
      rating: '4.8',
      reviewsCount: 132,
      price: '1 200 DA',
      phone: '+213552334455',
      phoneDisplay: '+213 552 33 44 55',
      available: true,
      initials: 'RD',
      photo: imgRafik,
      coords: [36.7525, 3.0420],
      services: ['Diagnostic électronique', 'Batterie & alternateur', 'Allumage & injection', 'Dépannage sur place'],
      bio: 'Très apprécié pour les diagnostics précis sur véhicules européens et asiatiques récents.'
    },
  {
      id: 'mec-3',
      type: 'mecanicien',
      name: 'MT Services',
      job: 'Mécanicien généraliste & électricité auto',
      vehicle: 'Fourgon Atelier �0quipé',
      license: 'CERTIF: MEC-6120',
      city: 'Bab Ezzouar',
      address: 'Quartier d�"Affaires, Bab Ezzouar',
      distance: '12,0 km',
      eta: '20 min',
      rating: '4.9',
      reviewsCount: 89,
      price: '1 400 DA',
      phone: '+213662998877',
      phoneDisplay: '+213 662 99 88 77',
      available: true,
      initials: 'MT',
      photo: imgFares,
      coords: [36.7213, 3.1822],
      services: ['�0lectricité automobile', 'Freinage & suspension', 'Batterie & démarreur'],
      bio: 'Spécialiste électricité auto et pannes de démarrage à froid.'
    },
  {
      id: 'mec-4',
      type: 'mecanicien',
      name: 'Garage Benchabane',
      job: 'Garage & Mécanique générale',
      vehicle: 'Atelier Fixe & Déplacement',
      license: 'CERTIF: MEC-7734',
      city: 'Rouiba',
      address: 'Route Nationale N°5, Rouiba',
      distance: '20,0 km',
      eta: '30 min',
      rating: '4.8',
      reviewsCount: 175,
      price: '1 600 DA',
      phone: '+213771445566',
      phoneDisplay: '+213 771 44 55 66',
      available: true,
      initials: 'GB',
      photo: imgAbdennour,
      coords: [36.7385, 3.2845],
      services: ['Révision complète', 'Diagnostic moteur', 'Embrayage & boîte'],
      bio: 'Garage agréé avec équipe de techniciens qualifiés et pièces garanties.'
    }
];

export const ALL_PROVIDERS = [...DEPANNAGE_PROVIDERS, ...MECHANIC_PROVIDERS];

export const INITIAL_MESSAGES = [];

export const INITIAL_WORKER_REQUESTS = [
  {
    id: 'REQ-142',
    clientName: 'Yahiaten Youcef',
    avatar: imgYoucef,
    initials: 'YY',
    vehicle: 'Renault Clio 2018 · 00123-118-35',
    issue: 'Problème de batterie',
    location: 'Boumerdès centre',
    coords: [36.7580, 3.4720],
    price: '800 DA',
    status: 'pending',
    time: 'Il y a 3 min'
  },
  {
    id: 'REQ-143',
    clientName: 'Brahimi Ahmed',
    avatar: imgAhmed,
    initials: 'BA',
    vehicle: 'Volkswagen Tiguan 2015',
    issue: 'Problème de moteur',
    location: 'Rouiba Alger',
    coords: [36.7380, 3.2820],
    price: '1 500 DA',
    status: 'pending',
    time: 'Il y a 9 min'
  }
];

export const INITIAL_EMPLOYEES = [
  {
    id: 'emp-1',
    name: 'Abdennour Djemiet',
    role: 'Dépanneur',
    email: 'abdennour.djemiet@depannego.dz',
    phone: '+213 770 55 66 77',
    photo: imgAbdennour,
    initials: 'AD',
    status: 'Actif',
    weeklyHours: '31 hrs',
    annualHours: '89 hrs',
    rating: '4.4',
    interventions: 52,
    schedule: [
      { day: 'Aujourd�"hui', service: '08 hrs', start: '09:30 AM', end: '05:30 PM' },
      { day: 'Sep 22, 2026', service: '09 hrs', start: '09:30 AM', end: '06:30 PM' },
      { day: 'Sep 23, 2026', service: '06 hrs', start: '09:30 AM', end: '03:30 PM' },
      { day: 'Sep 24, 2026', service: '08 hrs', start: '09:30 AM', end: '05:30 PM' }
    ]
  },
  {
    id: 'emp-2',
    name: 'Fares Mécanique',
    role: 'Dépanneur',
    email: 'fares.mecanique@depannego.dz',
    phone: '+213 551 98 76 54',
    photo: imgFares,
    initials: 'FM',
    status: 'Actif',
    weeklyHours: '36 hrs',
    annualHours: '112 hrs',
    rating: '4.7',
    interventions: 96,
    schedule: [
      { day: 'Aujourd�"hui', service: '08 hrs', start: '08:30 AM', end: '04:30 PM' },
      { day: 'Sep 22, 2026', service: '09 hrs', start: '09:00 AM', end: '06:00 PM' }
    ]
  },
  {
    id: 'emp-3',
    name: 'Ramzy Boukhalfa',
    role: 'Dépanneur',
    email: 'ramzy.boukhalfa@depannego.dz',
    phone: '+213 661 22 33 44',
    photo: imgRamzy,
    initials: 'RB',
    status: 'Actif',
    weeklyHours: '29 hrs',
    annualHours: '78 hrs',
    rating: '4.5',
    interventions: 64,
    schedule: [
      { day: 'Aujourd�"hui', service: '07 hrs', start: '10:00 AM', end: '05:00 PM' },
      { day: 'Sep 22, 2026', service: '08 hrs', start: '09:30 AM', end: '05:30 PM' }
    ]
  },
  {
    id: 'emp-4',
    name: 'Zineddine Nabach',
    role: 'Dépanneur',
    email: 'zineddine.nebbache@depannego.dz',
    phone: '+213 550 12 34 56',
    photo: imgZineddine,
    initials: 'ZN',
    status: 'Actif',
    weeklyHours: '40 hrs',
    annualHours: '148 hrs',
    rating: '4.9',
    interventions: 148,
    schedule: [
      { day: 'Aujourd�"hui', service: '08 hrs', start: '09:30 AM', end: '05:30 PM' },
      { day: 'Sep 22, 2026', service: '09 hrs', start: '09:30 AM', end: '06:30 PM' }
    ]
  },
  {
    id: 'emp-5',
    name: 'Rafik Diagnostic',
    role: 'Mécanicien',
    email: 'rafik.diagnostic@depannego.dz',
    phone: '+213 552 33 44 55',
    photo: imgRafik,
    initials: 'RD',
    status: 'Actif',
    weeklyHours: '31 hrs',
    annualHours: '89 hrs',
    rating: '4.8',
    interventions: 132,
    schedule: [
      { day: 'Aujourd�"hui', service: '08 hrs', start: '09:30 AM', end: '05:30 PM' },
      { day: 'Sep 22, 2026', service: '09 hrs', start: '09:30 AM', end: '06:30 PM' },
      { day: 'Sep 23, 2026', service: '06 hrs', start: '09:30 AM', end: '03:30 PM' },
      { day: 'Sep 24, 2026', service: '08 hrs', start: '09:30 AM', end: '05:30 PM' }
    ]
  },
  {
    id: 'emp-6',
    name: 'Turbo Expert',
    role: 'Mécanicien',
    email: 'turbo.expert@depannego.dz',
    phone: '+213 554 77 88 99',
    photo: imgTurbo,
    initials: 'TE',
    status: 'Actif',
    weeklyHours: '38 hrs',
    annualHours: '124 hrs',
    rating: '4.7',
    interventions: 110,
    schedule: [
      { day: 'Aujourd�"hui', service: '08 hrs', start: '09:00 AM', end: '05:00 PM' }
    ]
  },
  {
    id: 'emp-7',
    name: 'Garage Benchabane',
    role: 'Mécanicien',
    email: 'garage.benchabane@depannego.dz',
    phone: '+213 771 44 55 66',
    photo: imgAbdennour,
    initials: 'GB',
    status: 'Actif',
    weeklyHours: '42 hrs',
    annualHours: '165 hrs',
    rating: '4.8',
    interventions: 175,
    schedule: [
      { day: 'Aujourd�"hui', service: '09 hrs', start: '08:30 AM', end: '05:30 PM' }
    ]
  }
];

export const DEFAULT_USER_AVATAR = imgYoucef;
export const DEFAULT_ADMIN_AVATAR = imgAdmin;
