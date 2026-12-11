import React from 'react';
import { Truck } from 'lucide-react';
import { PageHeader } from '../../../app/layouts/AppLayout.jsx';
import { useAppData } from '../../../context/AppDataContext.jsx';

export default function DriverHistoryPage() {
  const { historyList } = useAppData();

  return (
    <>
      <PageHeader title="Historique" backTarget="home" />
      <div className="page">
        <h1>Mes interventions</h1>
        {historyList.map((item) => (
          <div className="history-item" key={item.id}>
            <div className="history-icon">
              <Truck size={19} />
            </div>
            <div>
              <b>{item.title}</b>
              <small>
                #{item.id} · {item.date} · {item.status}
              </small>
            </div>
            <span>{item.price}</span>
          </div>
        ))}
      </div>
    </>
  );
}
