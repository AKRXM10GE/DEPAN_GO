import React from 'react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import AdminAddProForm from '../components/AdminAddProForm.jsx';

export default function AdminEmployeeAddPage() {
  const { createPro } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  return (
    <>
      <PageHeader title="Nouveau professionnel" backTarget="admin-employees" />
      <div className="page">
        <div className="eyebrow">GESTION DÉPANNEURS & MÉCANICIENS</div>
        <h1>Ajouter un professionnel</h1>
        <p className="muted">
          Il apparaîtra tout de suite dans la liste des employés, et côté conducteur dans la liste et sur la carte.
        </p>
        <AdminAddProForm
          onCancel={() => go('admin-employees')}
          onCreate={(d) => {
            const pro = createPro({
              name: d.name,
              roleLabel: d.role,
              phone: d.phone,
              email: d.email,
              commune: d.commune
            });
            notify(`${pro.name} ajouté (${d.role} · ${d.commune})`);
            go('admin-employees');
          }}
        />
      </div>
    </>
  );
}
