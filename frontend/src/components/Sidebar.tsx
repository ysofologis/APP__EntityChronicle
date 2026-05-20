import React, { useEffect, useState } from 'react';
import {
  IonContent,
  IonList,
  IonItem,
  IonLabel,
  IonBadge,
  IonIcon,
  IonMenu,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonSpinner,
  IonMenuToggle,
} from '@ionic/react';
import { useNavigate, useLocation } from 'react-router-dom';
import { addCircleOutline, alertCircleOutline, timerOutline, homeOutline, shareOutline, searchOutline, cloudUploadOutline } from 'ionicons/icons';
import { api } from '../services/api';
import type { Entity, Alert } from '../types';

const Sidebar: React.FC = () => {
  const [entities, setEntities] = useState<Entity[]>([]);
  const [alertCounts, setAlertCounts] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    loadEntities();
  }, [location.pathname]);

  async function loadEntities() {
    try {
      const list = await api.listEntities();
      setEntities(list);

      // Fetch unread alert counts per entity
      const counts: Record<string, number> = {};
      for (const e of list) {
        try {
          const alerts = await api.getAlerts(e.id, { unread_only: true });
          if (alerts.length > 0) {
            counts[e.id] = alerts.length;
          }
        } catch {
          // skip
        }
      }
      setAlertCounts(counts);
    } catch (err) {
      console.error('Failed to load entities', err);
    } finally {
      setLoading(false);
    }
  }

  function handleNav(path: string) {
    navigate(path);
  }

  return (
    <IonMenu contentId="main" side="start">
      <IonHeader>
        <IonToolbar>
          <IonTitle className="sidebar-header">
            <IonIcon icon={alertCircleOutline} style={{ marginRight: 8 }} />
            EntityChronicle
          </IonTitle>
        </IonToolbar>
      </IonHeader>
      <IonContent>
        {loading ? (
          <div style={{ padding: 20, textAlign: 'center' }}>
            <IonSpinner />
          </div>
        ) : (
          <IonList>
            <IonMenuToggle>
              <IonItem
                button
                onClick={() => handleNav('/')}
                detail={false}
                lines="none"
              >
                <IonIcon icon={homeOutline} slot="start" />
                <IonLabel>Dashboard</IonLabel>
              </IonItem>
            </IonMenuToggle>
            <IonMenuToggle>
              <IonItem
                button
                onClick={() => handleNav('/search')}
                detail={false}
                lines="none"
              >
                <IonIcon icon={searchOutline} slot="start" />
                <IonLabel>Search</IonLabel>
              </IonItem>
            </IonMenuToggle>
            <IonMenuToggle>
              <IonItem
                button
                onClick={() => handleNav('/graph')}
                detail={false}
                lines="none"
              >
                <IonIcon icon={shareOutline} slot="start" />
                <IonLabel>Entity Graph</IonLabel>
              </IonItem>
            </IonMenuToggle>
            <IonMenuToggle>
              <IonItem
                button
                onClick={() => handleNav('/import')}
                detail={false}
                lines="none"
              >
                <IonIcon icon={cloudUploadOutline} slot="start" />
                <IonLabel>Batch Import</IonLabel>
              </IonItem>
            </IonMenuToggle>
            {entities.map((entity) => (
              <IonMenuToggle key={entity.id}>
                <IonItem
                  button
                  onClick={() => handleNav(`/entities/${entity.id}`)}
                  detail={false}
                >
                  <IonLabel>{entity.name}</IonLabel>
                  {alertCounts[entity.id] && (
                    <IonBadge color="danger" slot="end">
                      {alertCounts[entity.id]}
                    </IonBadge>
                  )}
                </IonItem>
              </IonMenuToggle>
            ))}
            <IonMenuToggle>
              <IonItem
                button
                onClick={() => handleNav('/scheduler')}
                detail={false}
              >
                <IonIcon icon={timerOutline} slot="start" />
                <IonLabel>News Scheduler</IonLabel>
              </IonItem>
            </IonMenuToggle>
            <IonMenuToggle>
              <IonItem
                button
                onClick={() => handleNav('/entities')}
                detail={false}
                lines="none"
              >
                <IonIcon icon={addCircleOutline} slot="start" />
                <IonLabel color="primary">Add Entity</IonLabel>
              </IonItem>
            </IonMenuToggle>
          </IonList>
        )}
      </IonContent>
    </IonMenu>
  );
};

export default Sidebar;
