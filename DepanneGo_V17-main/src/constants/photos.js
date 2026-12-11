// Photos réelles (chargées depuis Internet). Si la connexion échoue,
// l'application revient automatiquement aux images locales de /assets/images.
import imgZineddine from '../assets/images/depanneur-zineddine.jpg';
import imgFares from '../assets/images/depanneur-fares.jpg';
import imgRamzy from '../assets/images/depanneur-ramzy.jpg';
import imgAbdennour from '../assets/images/depanneur-abdennour.jpg';
import imgRafik from '../assets/images/mechanic-rafik.jpg';
import imgTurbo from '../assets/images/mechanic-turbo.jpg';
import imgYoucef from '../assets/images/driver-youcef.jpg';
import imgAhmed from '../assets/images/driver-ahmed.jpg';
import imgAdmin from '../assets/images/admin-avatar.jpg';

const portrait = (n) => `https://randomuser.me/api/portraits/men/${n}.jpg`;

// Image locale -> portrait réel
export const PORTRAITS = new Map([
  [imgZineddine, portrait(32)],
  [imgFares, portrait(46)],
  [imgRamzy, portrait(22)],
  [imgAbdennour, portrait(75)],
  [imgRafik, portrait(85)],
  [imgTurbo, portrait(36)],
  [imgYoucef, 'https://i.pinimg.com/1200x/cd/05/9f/cd059f185ef36eeb19ea5deeec943e59.jpg'],
  [imgAhmed, portrait(64)],
  [imgAdmin, portrait(52)]
]);

// Photos Unsplash (licence Unsplash, usage libre)
const unsplash = (id, w = 1400) =>
  `https://images.unsplash.com/${id}?auto=format&fit=crop&q=70&w=${w}`;

export const SCENES = {
  // dépanneuse jaune + dépanneur en tenue (onboarding, connexion, espace pro)
  towOperator: unsplash('photo-1738101996177-13110d20a973'),
  // dépanneuse plateau blanche (carte « Dépanneur » de l'accueil, profil)
  towTruck: 'https://i.pinimg.com/736x/7f/5f/f8/7f5ff835e5331aca57bff1b18b842151.jpg',
  // dépanneuse qui transporte des voitures (pages Connexion / Inscription)
  towLogin: unsplash('photo-1761917904658-2a9ecb84a169'),
  // téléphone avec le GPS sur le tableau de bord (onboarding « Suivi en temps réel »)
  gpsPhone: unsplash('photo-1619741982598-7cb8a7959476'),
  // mécanicien sous le capot (carte « Mécanicien » de l'accueil)
  mechanic: 'https://i.pinimg.com/1200x/85/42/9f/85429f36c010cacfd8070392a988ecbe.jpg',
  workshop: unsplash('photo-1727893119356-1702fe921cf9')
};
