import React, { useEffect, useState } from 'react';
import { PageHeader } from '../../app/layouts/AppLayout.jsx';
import Field from '../../components/forms/Field.jsx';
import PrimaryButton from '../../components/ui/PrimaryButton.jsx';
import { ALGIERS_PLACES } from '../../constants/algiersPlaces.js';
import { ROLES } from '../../constants/roles.js';
import { useAppData } from '../../context/AppDataContext.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { useNavigation } from '../../context/NavigationContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import { depanneurService } from '../depanneur/services/depanneurService.js';
import { mechanicService } from '../mechanic/services/mechanicService.js';
import {
  driverService,
  formatVehicleLabel,
  parseVehicleLabel
} from '../driver/services/driverService.js';

export default function ProfileEditPage() {
  const { role, userProfile, setUserProfile, applyAuthenticatedUser } = useAuth();
  const { setDriverProfileData, setVehicleInput } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  const [name, setName] = useState(userProfile.name || '');
  const [phone, setPhone] = useState(userProfile.phone || '');
  const [vehicle, setVehicle] = useState(userProfile.vehicle || '');

  // Depanneur & Mechanic professional fields
  const [businessName, setBusinessName] = useState('');
  const [businessPhone, setBusinessPhone] = useState('');
  const [truckType, setTruckType] = useState('');
  const [specialty, setSpecialty] = useState('');
  const [experienceYears, setExperienceYears] = useState('');
  const [commune, setCommune] = useState('Alger Centre');
  const [address, setAddress] = useState('');
  const [basePrice, setBasePrice] = useState('');
  const [saving, setSaving] = useState(false);

  const backTarget = role === ROLES.DRIVER ? 'profile' : 'worker-profile';

  useEffect(() => {
    if (role !== ROLES.DEPANNEUR && role !== ROLES.MECHANIC) return undefined;
    let active = true;
    const loader =
      role === ROLES.DEPANNEUR ? depanneurService.getMyProfile() : mechanicService.getMyProfile();
    loader
      .then((prof) => {
        if (!active || !prof) return;
        setBusinessName(prof.business_name || '');
        setBusinessPhone(prof.phone || '');
        setTruckType(prof.truck_type || '');
        setSpecialty(prof.specialty || '');
        setExperienceYears(prof.experience_years != null ? String(prof.experience_years) : '');
        setCommune(prof.commune || 'Alger Centre');
        setAddress(prof.address || '');
        setBasePrice(prof.base_price != null ? String(prof.base_price) : '');
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [role]);

  const handleSave = async () => {
    if (!name.trim()) {
      notify('Le nom complet est requis.');
      return;
    }

    setSaving(true);
    try {
      const updatedUser = await driverService.updateAccountMe({
        full_name: name.trim(),
        phone: phone.trim()
      });
      applyAuthenticatedUser(updatedUser);

      if (role === ROLES.DRIVER) {
        const vehiclePayload = parseVehicleLabel(vehicle);
        const updatedDriverProfile = await driverService.updateDriverProfile(vehiclePayload);
        setDriverProfileData(updatedDriverProfile);
        const formattedVehicle = formatVehicleLabel(updatedDriverProfile) || vehicle.trim();
        setVehicleInput(formattedVehicle);
        setUserProfile((prev) => ({ ...prev, vehicle: formattedVehicle }));
      } else if (role === ROLES.DEPANNEUR) {
        const place = ALGIERS_PLACES.find((pl) => pl.name === commune);
        const depPayload = {
          business_name: businessName.trim(),
          phone: businessPhone.trim(),
          truck_type: truckType.trim(),
          commune,
          city: 'Alger',
          address: address.trim() || `${commune}, Alger`,
          ...(basePrice !== '' ? { base_price: Number(basePrice) } : {}),
          ...(place ? { latitude: place.coords[0], longitude: place.coords[1] } : {})
        };
        await depanneurService.updateMyProfile(depPayload);
      } else if (role === ROLES.MECHANIC) {
        const place = ALGIERS_PLACES.find((pl) => pl.name === commune);
        const mechPayload = {
          business_name: businessName.trim(),
          phone: businessPhone.trim(),
          specialty: specialty.trim(),
          ...(experienceYears !== '' ? { experience_years: Number(experienceYears) } : {}),
          commune,
          city: 'Alger',
          address: address.trim() || `${commune}, Alger`,
          ...(basePrice !== '' ? { base_price: Number(basePrice) } : {}),
          ...(place ? { latitude: place.coords[0], longitude: place.coords[1] } : {})
        };
        await mechanicService.updateMyProfile(mechPayload);
      }

      notify('Informations mises à jour');
      go(backTarget);
    } catch (error) {
      notify(error?.message || 'Impossible de mettre à jour le profil.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <PageHeader title="Informations de compte" backTarget={backTarget} />
      <div className="page">
        <div className="auth-card">
          <Field
            label="NOM COMPLET"
            placeholder="Nom"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Field
            label="TÉLÉPHONE PERSONNEL"
            placeholder="+213..."
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
          />
          <Field
            label="ADRESSE EMAIL"
            placeholder="Email"
            value={userProfile.email}
            disabled
            onChange={() => {}}
          />
          {role === ROLES.DRIVER && (
            <Field
              label="VÉHICULE PRINCIPAL"
              placeholder="Ex: Renault Clio · 2018 · 00123-118-35"
              value={vehicle}
              onChange={(e) => setVehicle(e.target.value)}
            />
          )}
          {(role === ROLES.DEPANNEUR || role === ROLES.MECHANIC) && (
            <>
              <Field
                label="NOM COMMERCIAL / ATELIER"
                placeholder={role === ROLES.MECHANIC ? 'Ex: Turbo Diagnostic Alger' : 'Ex: Dépannage Express Alger'}
                value={businessName}
                onChange={(e) => setBusinessName(e.target.value)}
              />
              <Field
                label="TÉLÉPHONE PROFESSIONNEL"
                placeholder="+213..."
                value={businessPhone}
                onChange={(e) => setBusinessPhone(e.target.value)}
              />
              {role === ROLES.DEPANNEUR ? (
                <Field
                  label="TYPE DE DÉPANNEUSE"
                  placeholder="Ex: Plateau hydraulique"
                  value={truckType}
                  onChange={(e) => setTruckType(e.target.value)}
                />
              ) : (
                <>
                  <Field
                    label="SPÉCIALITÉ"
                    placeholder="Ex: Diagnostic moteur & électricité"
                    value={specialty}
                    onChange={(e) => setSpecialty(e.target.value)}
                  />
                  <Field
                    label="ANNÉES D’EXPÉRIENCE"
                    type="number"
                    placeholder="5"
                    value={experienceYears}
                    onChange={(e) => setExperienceYears(e.target.value)}
                  />
                </>
              )}
              <label className="field">
                <span>COMMUNE D’INTERVENTION</span>
                <select
                  className="field-select"
                  value={commune}
                  onChange={(e) => setCommune(e.target.value)}
                >
                  {ALGIERS_PLACES.map((pl) => (
                    <option key={pl.name} value={pl.name}>
                      {pl.name}
                    </option>
                  ))}
                </select>
              </label>
              <Field
                label="ADRESSE"
                placeholder="Ex: Rue Didouche Mourad, Alger"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
              <Field
                label="TARIF DE BASE (DZD)"
                type="number"
                placeholder="1500"
                value={basePrice}
                onChange={(e) => setBasePrice(e.target.value)}
              />
            </>
          )}
          <PrimaryButton onClick={handleSave} disabled={saving}>
            {saving ? 'Enregistrement...' : 'Enregistrer les modifications'}
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
