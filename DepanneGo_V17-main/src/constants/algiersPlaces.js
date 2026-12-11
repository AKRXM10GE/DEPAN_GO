// Communes et quartiers de la wilaya d'Alger (coordonnées approximatives du centre).
// Utilisé pour la barre de recherche de position et l'inscription des professionnels.
export const ALGIERS_PLACES = [
  { name: 'Alger Centre', coords: [36.7729, 3.0588] },
  { name: 'Sidi M’Hamed', coords: [36.763, 3.056] },
  { name: 'Belouizdad (Belcourt)', coords: [36.7553, 3.07] },
  { name: 'El Madania', coords: [36.747, 3.067] },
  { name: 'La Casbah', coords: [36.785, 3.06] },
  { name: 'Bab El Oued', coords: [36.79, 3.051] },
  { name: 'Bouzaréah', coords: [36.788, 3.017] },
  { name: 'El Biar', coords: [36.768, 3.03] },
  { name: 'Hydra', coords: [36.74, 3.03] },
  { name: 'Ben Aknoun', coords: [36.756, 3.011] },
  { name: 'Dely Ibrahim', coords: [36.755, 2.985] },
  { name: 'Chéraga', coords: [36.767, 2.956] },
  { name: 'Ouled Fayet', coords: [36.733, 2.948] },
  { name: 'Draria', coords: [36.717, 2.997] },
  { name: 'Saïd Hamdine', coords: [36.733, 3.042] },
  { name: 'Bir Mourad Raïs', coords: [36.736, 3.051] },
  { name: 'Birkhadem', coords: [36.714, 3.05] },
  { name: 'Kouba', coords: [36.728, 3.083] },
  { name: 'Hussein Dey', coords: [36.742, 3.095] },
  { name: 'Mohammadia', coords: [36.733, 3.145] },
  { name: 'El Harrach', coords: [36.72, 3.133] },
  { name: 'Baraki', coords: [36.666, 3.096] },
  { name: 'Bab Ezzouar', coords: [36.7213, 3.183] },
  { name: 'Bordj El Kiffan', coords: [36.748, 3.193] },
  { name: 'Dar El Beïda', coords: [36.714, 3.212] },
  { name: 'Rouiba', coords: [36.7385, 3.2845] },
  { name: 'Réghaïa', coords: [36.7455, 3.3385] },
  { name: 'Aïn Benian', coords: [36.802, 2.922] },
  { name: 'Staouéli', coords: [36.757, 2.885] },
  { name: 'Zéralda', coords: [36.711, 2.842] }
];

export const normalize = (s = '') =>
  s
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[’']/g, ' ')
    .trim();
