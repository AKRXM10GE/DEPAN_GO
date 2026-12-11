import React, { useState } from 'react';
import { ChevronRight, Plus, Search } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';

export default function AdminEmployeesPage({ isSearchMode = false }) {
  const { employees, setSelectedEmployeeId } = useAppData();
  const { go } = useNavigation();
  const [employeeSearch, setEmployeeSearch] = useState('');

  const filteredEmps = employees.filter(
    (e) =>
      e.name.toLowerCase().includes(employeeSearch.toLowerCase()) ||
      e.role.toLowerCase().includes(employeeSearch.toLowerCase())
  );

  return (
    <>
      <PageHeader
        title={isSearchMode ? 'Recherche d’employés' : 'Tous les employés'}
        backTarget="admin-dashboard"
      />
      <div className="page">
        <div className="eyebrow">GESTION DÉPANNEURS & MÉCANICIENS</div>
        <h1>{isSearchMode ? 'Recherche' : 'Tous les employés'}</h1>

        <div className="admin-emp-toolbar">
          <div className="search-input">
            <Search size={17} />
            <input
              placeholder="Rechercher Rafik diagnostic, Zineddine, Fares..."
              value={employeeSearch}
              onChange={(e) => setEmployeeSearch(e.target.value)}
            />
          </div>
          <PrimaryButton onClick={() => go('admin-employee-add')}>
            <Plus size={17} /> Ajouter un dépanneur / mécanicien
          </PrimaryButton>
        </div>

        <div className="cards-grid-responsive">
          {filteredEmps.map((emp) => (
            <button
              type="button"
              className="settings-row employee-row"
              key={emp.id}
              onClick={() => {
                setSelectedEmployeeId(emp.id);
                go('admin-employee-detail');
              }}
            >
              <Avatar src={emp.photo} initials={emp.initials} />
              <div className="emp-info-col">
                <b>{emp.name}</b>
                <small>
                  {emp.role} · ★ {emp.rating} · {emp.status}
                </small>
              </div>
              <ChevronRight size={17} />
            </button>
          ))}
        </div>
        {filteredEmps.length === 0 && <p className="empty">Aucun employé trouvé.</p>}
      </div>
    </>
  );
}
