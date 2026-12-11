import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import ProviderCard from '../../../components/ui/ProviderCard.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { isAlgiersProvider } from '../../../utils/geoFilters.js';

export default function FavoritesPage() {
  const { allProviders, favorites, toggleFavorite, setSelectedProvider } = useAppData();
  const { go } = useNavigation();

  const favItems = allProviders.filter(
    (p) => favorites.includes(p.id) && (p.type !== 'depanneur' || isAlgiersProvider(p))
  );

  return (
    <>
      <PageHeader title="Mes favoris" backTarget="home" />
      <div className="page">
        <h1>Professionnels favoris</h1>
        <div className="cards-grid-responsive">
          {favItems.map((p) => (
            <ProviderCard
              key={p.id}
              item={p}
              isFavorite
              onToggleFav={toggleFavorite}
              onClick={() => {
                setSelectedProvider(p);
                go('provider-detail');
              }}
              onCall={(item) => {
                setSelectedProvider(item);
                go('provider-call');
              }}
            />
          ))}
        </div>
        {favItems.length === 0 && (
          <p className="empty">Vous n'avez pas encore de favoris. Cliquez sur l'icône cœur d'un prestataire.</p>
        )}
      </div>
    </>
  );
}
