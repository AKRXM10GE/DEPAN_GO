// La liste publique des dépanneurs est limitée à la wilaya d'Alger.
// Rouiba est incluse (commune de la wilaya d'Alger), Boumerdès est exclue.
export const isAlgiersProvider = (provider) => {
  const location = `${provider?.city || ''} ${provider?.address || ''}`.toLowerCase();
  if (/boumerd[eè]s/.test(location)) return false;
  return /alger|rouiba|r[eé]gha[iï]a|dar el be[iï]da|bab ezzouar|hydra|kouba|bordj el kiffan|el harrach/.test(location);
};
