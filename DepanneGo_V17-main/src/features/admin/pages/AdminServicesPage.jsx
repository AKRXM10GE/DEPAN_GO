import React, { useCallback, useEffect, useState } from 'react';
import { Pencil, Plus, Trash2, Wrench } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import Field from '../../../components/forms/Field.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { adminService } from '../services/adminService.js';

const EMPTY_FORM = {
  name: '',
  category: 'TOWING',
  icon: 'wrench',
  description: '',
  is_active: true
};

const CATEGORIES = ['TOWING', 'BATTERY', 'TIRE', 'FUEL', 'ENGINE', 'OTHER'];

export default function AdminServicesPage() {
  const { notify } = useToast();

  const [services, setServices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [serviceToDelete, setServiceToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadServices = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const list = await adminService.listServices();
      setServices(list);
    } catch (err) {
      setError(err?.message || 'Impossible de charger le catalogue.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadServices();
  }, [loadServices]);

  const resetForm = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
  };

  const startEdit = (item) => {
    setEditingId(item.id);
    setForm({
      name: item.name || '',
      category: item.category || 'OTHER',
      icon: item.icon || '',
      description: item.description || '',
      is_active: Boolean(item.is_active)
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.name.trim()) {
      notify('Le nom du service est obligatoire.');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        name: form.name.trim(),
        category: form.category.trim(),
        icon: form.icon.trim(),
        description: form.description.trim(),
        is_active: Boolean(form.is_active)
      };
      if (editingId) {
        await adminService.updateService(editingId, payload);
        notify('Service mis à jour.');
      } else {
        await adminService.createService(payload);
        notify('Service créé dans le catalogue.');
      }
      resetForm();
      await loadServices();
    } catch (err) {
      notify(err?.message || "Impossible d'enregistrer le service.");
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (item) => {
    try {
      await adminService.updateService(item.id, { is_active: !item.is_active });
      notify(!item.is_active ? 'Service activé.' : 'Service désactivé.');
      await loadServices();
    } catch (err) {
      notify(err?.message || 'Impossible de modifier le statut.');
    }
  };

  const handleDeleteConfirm = async () => {
    if (!serviceToDelete) return;
    setDeleting(true);
    try {
      await adminService.deleteService(serviceToDelete.id);
      notify('Service supprimé du catalogue.');
      if (editingId === serviceToDelete.id) {
        resetForm();
      }
      setServiceToDelete(null);
      await loadServices();
    } catch (err) {
      notify(err?.message || 'Impossible de supprimer ce service.');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <>
      <PageHeader title="Catalogue des services" backTarget="admin-dashboard" />
      <div className="page">
        <div className="eyebrow">ADMINISTRATION · RÉFÉRENTIEL MÉTIER</div>
        <h1>Gestion du catalogue</h1>

        <div className="desktop-two-col">
          <form className="admin-card" onSubmit={handleSubmit}>
            <h2>{editingId ? 'Modifier un service' : 'Ajouter un service'}</h2>
            <Field
              label="NOM DU SERVICE"
              value={form.name}
              placeholder="Ex: Remorquage plateau"
              onChange={(e) => setForm((prev) => ({ ...prev, name: e.target.value }))}
            />
            <label className="field">
              <span>CATÉGORIE</span>
              <select
                className="field-select"
                value={form.category}
                onChange={(e) => setForm((prev) => ({ ...prev, category: e.target.value }))}
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </label>
            <Field
              label="ICÔNE (NOM LUCIDE)"
              value={form.icon}
              placeholder="Ex: truck, battery-charging, wrench"
              onChange={(e) => setForm((prev) => ({ ...prev, icon: e.target.value }))}
            />
            <label className="field">
              <span>DESCRIPTION</span>
              <textarea
                rows="3"
                placeholder="Description détaillée du service..."
                value={form.description}
                onChange={(e) => setForm((prev) => ({ ...prev, description: e.target.value }))}
              />
            </label>
            <label className="field" style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
              <input
                type="checkbox"
                checked={form.is_active}
                onChange={(e) => setForm((prev) => ({ ...prev, is_active: e.target.checked }))}
              />
              <span>Service actif et visible publiquement</span>
            </label>
            <div className="admin-actions" style={{ marginTop: 12 }}>
              <PrimaryButton type="submit" disabled={saving}>
                <Plus size={16} />{' '}
                {saving
                  ? 'Enregistrement...'
                  : editingId
                    ? 'Mettre à jour'
                    : 'Créer le service'}
              </PrimaryButton>
              {editingId && (
                <button type="button" className="btn btn-outline" onClick={resetForm}>
                  Annuler
                </button>
              )}
            </div>
          </form>

          <div>
            <h2 className="subheading">Services enregistrés ({services.length})</h2>
            {loading && <p className="muted">Chargement du catalogue...</p>}
            {error && <p className="empty">{error}</p>}
            {!loading && !error && services.length === 0 && (
              <p className="empty">Aucun service dans le catalogue.</p>
            )}
            <div className="cards-grid-responsive">
              {services.map((item) => (
                <div className="admin-card" key={item.id}>
                  <div className="tracking-person">
                    <div className="history-icon">
                      <Wrench size={18} />
                    </div>
                    <div style={{ flex: 1 }}>
                      <b>{item.name}</b>
                      <small>
                        {item.category || 'GENERAL'} ·{' '}
                        <span className={item.is_active ? 'green-text' : ''}>
                          {item.is_active ? 'Actif' : 'Inactif'}
                        </span>
                      </small>
                    </div>
                  </div>
                  {item.description && (
                    <p className="muted" style={{ marginTop: 8 }}>
                      {item.description}
                    </p>
                  )}
                  <div className="admin-actions" style={{ marginTop: 10, flexWrap: 'wrap' }}>
                    <button
                      type="button"
                      className="btn btn-outline"
                      onClick={() => startEdit(item)}
                    >
                      <Pencil size={14} /> Modifier
                    </button>
                    <button
                      type="button"
                      className="btn btn-outline"
                      onClick={() => handleToggleActive(item)}
                    >
                      {item.is_active ? 'Désactiver' : 'Activer'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-red"
                      onClick={() => setServiceToDelete(item)}
                    >
                      <Trash2 size={14} /> Supprimer
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {serviceToDelete && (
          <div className="confirm-overlay" onClick={() => setServiceToDelete(null)}>
            <div className="admin-card" onClick={(e) => e.stopPropagation()}>
              <h2>Supprimer ce service ?</h2>
              <p className="muted">
                Voulez-vous vraiment supprimer <b>{serviceToDelete.name}</b> du catalogue ?
              </p>
              <div className="admin-actions" style={{ marginTop: 12 }}>
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={() => setServiceToDelete(null)}
                >
                  Annuler
                </button>
                <button
                  type="button"
                  className="btn btn-red"
                  disabled={deleting}
                  onClick={handleDeleteConfirm}
                >
                  {deleting ? 'Suppression...' : 'Supprimer'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
