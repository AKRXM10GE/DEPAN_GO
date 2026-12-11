import React, { useState } from 'react';
import { ChevronRight, Search, Truck, Wrench } from 'lucide-react';
import { useNavigation } from '../../../context/NavigationContext.jsx';

export default function ServiceSearchDropdown() {
  const { go } = useNavigation();
  const [serviceMenu, setServiceMenu] = useState(false);

  return (
    <div className="home-search-wrap">
      <button
        type="button"
        className={`home-search ${serviceMenu ? 'is-open' : ''}`}
        onClick={() => setServiceMenu((v) => !v)}
        aria-expanded={serviceMenu}
      >
        <Search size={17} />
        <span>Quel service voulez-vous ?</span>
        <ChevronRight size={17} className="home-search-chevron" />
      </button>
      {serviceMenu && (
        <>
          <div className="service-menu-backdrop" onClick={() => setServiceMenu(false)} />
          <div className="service-menu" role="menu">
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setServiceMenu(false);
                go('providers');
              }}
            >
              <span className="service-menu-icon">
                <Truck size={18} />
              </span>
              <span className="service-menu-text">
                <b>Dépanneur</b>
                <small>Remorquage & dépannage rapide</small>
              </span>
              <ChevronRight size={16} />
            </button>
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setServiceMenu(false);
                go('mechanics');
              }}
            >
              <span className="service-menu-icon meca">
                <Wrench size={18} />
              </span>
              <span className="service-menu-text">
                <b>Mécanicien</b>
                <small>Diagnostic & réparation sur place</small>
              </span>
              <ChevronRight size={16} />
            </button>
          </div>
        </>
      )}
    </div>
  );
}
