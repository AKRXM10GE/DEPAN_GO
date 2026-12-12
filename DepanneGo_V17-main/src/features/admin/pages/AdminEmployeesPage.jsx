import React, { useCallback, useEffect, useState } from 'react';
import { ChevronRight, Search } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Avatar from '../../../components/common/Avatar.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { getInitials } from '../../../utils/formatters.js';
import { adminService } from '../services/adminService.js';

export default function AdminEmployeesPage({ isSearchMode = false }) {
  const { setSelectedEmployeeId } = useAppData();
  const { go } = useNavigation();

  const [tab, setTab] = useState('professionals'); // 'professionals' | 'users'
  const [search, setSearch] = useState('');
  const [providerTypeFilter, setProviderTypeFilter] = useState('ALL');
  const [approvalFilter, setApprovalFilter] = useState(isSearchMode ? 'PENDING' : 'ALL');
  const [roleFilter, setRoleFilter] = useState('ALL');
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ count: 0, next: null, previous: null, results: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadList = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'professionals') {
        const res = await adminService.listProfessionals({
          search: search.trim(),
          provider_type: providerTypeFilter,
          approval_status: approvalFilter,
          page
        });
        setData(res);
      } else {
        const res = await adminService.listUsers({
          search: search.trim(),
          role: roleFilter,
          page
        });
        setData(res);
      }
    } catch (err) {
      setError(err?.message || 'Erreur lors du chargement.');
    } finally {
      setLoading(false);
    }
  }, [tab, search, providerTypeFilter, approvalFilter, roleFilter, page]);

  useEffect(() => {
    loadList();
  }, [loadList]);

  const items = data?.results || [];

  return (
    <>
      <PageHeader
        title={isSearchMode ? 'Recherche & Approbations' : 'Professionnels & Utilisateurs'}
        backTarget="admin-dashboard"
      />
      <div className="page">
        <div className="eyebrow">GESTION UTILISATEURS & PRESTATAIRES</div>
        <h1>{tab === 'professionals' ? 'Professionnels' : 'Comptes utilisateurs'}</h1>

        <div className="role-pills" style={{ marginBottom: 14 }}>
          <button
            type="button"
            className={tab === 'professionals' ? 'selected' : ''}
            onClick={() => {
              setTab('professionals');
              setPage(1);
            }}
          >
            Professionnels
          </button>
          <button
            type="button"
            className={tab === 'users' ? 'selected' : ''}
            onClick={() => {
              setTab('users');
              setPage(1);
            }}
          >
            Tous les utilisateurs
          </button>
        </div>

        <div className="admin-emp-toolbar">
          <div className="search-input">
            <Search size={17} />
            <input
              placeholder="Rechercher par nom, email, téléphone..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          {tab === 'professionals' ? (
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <select
                className="field-select"
                value={providerTypeFilter}
                onChange={(e) => {
                  setProviderTypeFilter(e.target.value);
                  setPage(1);
                }}
              >
                <option value="ALL">Tous les types</option>
                <option value="DEPANNEUR">Dépanneur</option>
                <option value="MECHANIC">Mécanicien</option>
              </select>
              <select
                className="field-select"
                value={approvalFilter}
                onChange={(e) => {
                  setApprovalFilter(e.target.value);
                  setPage(1);
                }}
              >
                <option value="ALL">Tous les statuts</option>
                <option value="PENDING">PENDING</option>
                <option value="APPROVED">APPROVED</option>
                <option value="REJECTED">REJECTED</option>
                <option value="SUSPENDED">SUSPENDED</option>
              </select>
            </div>
          ) : (
            <select
              className="field-select"
              value={roleFilter}
              onChange={(e) => {
                setRoleFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="ALL">Tous les rôles</option>
              <option value="DRIVER">DRIVER</option>
              <option value="DEPANNEUR">DEPANNEUR</option>
              <option value="MECHANIC">MECHANIC</option>
              <option value="ADMIN">ADMIN</option>
            </select>
          )}
        </div>

        {loading && <p className="muted">Chargement...</p>}
        {error && <p className="empty">{error}</p>}
        {!loading && !error && items.length === 0 && (
          <p className="empty">Aucun résultat trouvé.</p>
        )}

        <div className="cards-grid-responsive">
          {items.map((item) => {
            const title =
              tab === 'professionals'
                ? item.business_name || item.full_name || item.email
                : item.full_name || item.email;
            const subtitle =
              tab === 'professionals'
                ? `${item.provider_type} · ${item.approval_status} · ${
                    item.is_active ? 'Actif' : 'Inactif'
                  }`
                : `${item.role} · ${item.email} · ${item.is_active ? 'Actif' : 'Inactif'}`;

            return (
              <button
                type="button"
                className="settings-row employee-row"
                key={item.id}
                onClick={() => {
                  setSelectedEmployeeId(`${tab}:${item.id}`);
                  go('admin-employee-detail');
                }}
              >
                <Avatar src={null} initials={getInitials(title)} />
                <div className="emp-info-col">
                  <b>{title}</b>
                  <small>{subtitle}</small>
                </div>
                <ChevronRight size={17} />
              </button>
            );
          })}
        </div>

        {(data?.previous || data?.next) && (
          <div className="admin-actions" style={{ marginTop: 16 }}>
            <button
              type="button"
              className="btn btn-outline"
              disabled={!data?.previous}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Précédent
            </button>
            <button
              type="button"
              className="btn"
              disabled={!data?.next}
              onClick={() => setPage((p) => p + 1)}
            >
              Suivant
            </button>
          </div>
        )}
      </div>
    </>
  );
}
