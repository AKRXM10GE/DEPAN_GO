import React, { useState } from 'react';
import { ArrowRight, CheckCircle2, Star } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import PrimaryButton from '../../../components/ui/PrimaryButton.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';
import { useNavigation } from '../../../context/NavigationContext.jsx';
import { useToast } from '../../../context/ToastContext.jsx';
import { driverService } from '../services/driverService.js';

export default function RatingPage() {
  const { activeRequestId, selectedProvider } = useAppData();
  const { go } = useNavigation();
  const { notify } = useToast();

  const [rating, setRating] = useState(4);
  const [reviewComment, setReviewComment] = useState(
    'Intervention rapide et diagnostic clair, le mécanicien m’a bien conseillé.'
  );

  return (
    <>
      <PageHeader title="Évaluer le service" backTarget="tracking" />
      <div className="page">
        <div className="auth-card">
          <div className="success-icon">
            <CheckCircle2 size={34} />
          </div>
          <h1 className="center">Réparation terminée</h1>
          <p className="muted center">
            {activeRequestId} · {selectedProvider.name} ({selectedProvider.city})
          </p>

          <h2 className="center subheading">Quelle note donnez-vous ?</h2>
          <div className="rating-stars">
            {[1, 2, 3, 4, 5].map((n) => (
              <button
                type="button"
                key={n}
                className={n <= rating ? 'star-on' : ''}
                onClick={() => setRating(n)}
              >
                <Star fill="currentColor" size={30} />
              </button>
            ))}
          </div>
          <p className="center green-text">{rating} sur 5 · Très bien</p>

          <label className="field">
            <span>COMMENTAIRE</span>
            <textarea
              rows="4"
              value={reviewComment}
              onChange={(e) => setReviewComment(e.target.value)}
            />
          </label>

          <PrimaryButton
            onClick={async () => {
              await driverService.submitRating(activeRequestId, { rating, comment: reviewComment });
              notify('Merci ! Votre évaluation a été enregistrée.');
              go('home');
            }}
          >
            Envoyer mon évaluation <ArrowRight size={17} />
          </PrimaryButton>
        </div>
      </div>
    </>
  );
}
