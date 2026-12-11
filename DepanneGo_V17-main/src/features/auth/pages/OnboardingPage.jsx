import React, { useState } from 'react';
import { ArrowRight, CarFront, ShieldCheck, Truck, Wrench } from 'lucide-react';
import imgSuiviAlger from '../../../assets/images/suivi-alger-centre.webp';
import Logo from '../../../components/common/Logo.jsx';
import Photo from '../../../components/common/Photo.jsx';
import ThemeSwitch from '../../../components/common/ThemeSwitch.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { SCENES } from '../../../constants/photos.js';
import { useNavigation } from '../../../context/NavigationContext.jsx';

const SLIDES = [
  {
    step: 'STEP 1 OF 3',
    eyebrow: 'NEON NAVIGATOR V2.0',
    title: 'Assistance routière immédiate',
    desc: 'Localisez en quelques secondes un dépanneur ou un mécanicien agréé autour de votre position.',
    mode: 'rescue'
  },
  {
    step: 'STEP 2 OF 3',
    eyebrow: 'VERIFIED TECH · INSURED PROFESSIONALS',
    title: 'Professionnels de confiance',
    desc: 'Entrez en contact avec des mécaniciens et des services de dépannage vérifiés près de chez vous.',
    mode: 'mechanic'
  },
  {
    step: 'STEP 3 OF 3',
    eyebrow: 'GPS LIVE TRACKING · ALGER CENTRE',
    title: 'Suivi en temps réel',
    desc: 'Suivez la localisation de votre prestataire et son heure d’arrivée en temps réel, avec une précision GPS.',
    mode: 'map'
  }
];

export default function OnboardingPage() {
  const { go } = useNavigation();
  const [onboard, setOnboard] = useState(0);
  const currentSlide = SLIDES[onboard];

  return (
    <div className="onboarding">
      <div className="onboard-top">
        <Logo />
        <span className="step-badge">{currentSlide.step}</span>
        <div className="onboard-top-right">
          <ThemeSwitch />
          <button type="button" className="skip" onClick={() => go('login')}>
            SKIP
          </button>
        </div>
      </div>

      <div className="onboard-grid">
        <div className={`onboard-art ${currentSlide.mode === 'map' ? 'map' : ''}`}>
          {currentSlide.mode === 'map' ? (
            <img
              className="onboard-map-img"
              src={SCENES.gpsPhone}
              alt="Suivi en temps réel sur smartphone"
              onError={(e) => {
                if (!e.currentTarget.dataset.fallback) {
                  e.currentTarget.dataset.fallback = '1';
                  e.currentTarget.src = imgSuiviAlger;
                }
              }}
            />
          ) : (
            <div className="mechanic-illustration has-photo">
              {currentSlide.mode === 'rescue' ? (
                <video
                  className="onboard-photo onboard-video"
                  src="https://assets.mixkit.co/videos/47968/47968-720.mp4"
                  autoPlay
                  muted
                  loop
                  playsInline
                />
              ) : (
                <Photo key={currentSlide.mode} className="onboard-photo" src={SCENES.workshop} alt="" />
              )}
              <div className="glow-orb" />
              <span className="verified">
                <ShieldCheck size={13} /> VERIFIED TECH
              </span>
              <div className="hud-icons-cluster">
                <Wrench size={46} />
                <CarFront size={96} />
                <Truck size={46} />
              </div>
              <span className="art-caption">
                <ShieldCheck size={13} /> INSURED PROFESSIONALS
              </span>
            </div>
          )}
        </div>

        <div className="onboard-copy">
          <span className="eyebrow">{currentSlide.eyebrow}</span>
          <h1>{currentSlide.title}</h1>
          <p>{currentSlide.desc}</p>
          <div className="dots">
            {[0, 1, 2].map((idx) => (
              <i key={idx} className={onboard === idx ? 'dot-current' : ''} />
            ))}
          </div>
          <PrimaryButton onClick={() => (onboard < 2 ? setOnboard(onboard + 1) : go('login'))}>
            {onboard < 2 ? 'Suivant' : 'Commencer'} <ArrowRight size={17} />
          </PrimaryButton>
          {onboard > 0 && (
            <button type="button" className="skip" onClick={() => setOnboard(onboard - 1)}>
              ← Étape précédente
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
