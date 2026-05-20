import React, { useEffect, useState } from 'react';
import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonContent,
  IonCard,
  IonCardContent,
  IonCardHeader,
  IonCardTitle,
  IonButton,
  IonSpinner,
  IonToast,
  IonIcon,
  IonButtons,
  IonMenuButton,
  IonText,
} from '@ionic/react';
import {
  playOutline,
  stopOutline,
  refreshOutline,
  timeOutline,
  checkmarkCircleOutline,
  alertCircleOutline,
  newspaperOutline,
  analyticsOutline,
} from 'ionicons/icons';
import { api } from '../services/api';

interface SchedulerStatus {
  active: boolean;
  currently_running: boolean;
  last_run: string | null;
  total_runs: number;
}

const SchedulerPage: React.FC = () => {
  const [status, setStatus] = useState<SchedulerStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [toast, setToast] = useState<{ msg: string; color: string } | null>(null);
  const [pollInterval, setPollInterval] = useState(60);

  useEffect(() => {
    loadStatus();
    // Poll status every 3s while running
    const timer = window.setInterval(() => {
      loadStatus();
    }, 3000);
    return () => window.clearInterval(timer);
  }, []);

  async function loadStatus() {
    try {
      const s = await fetch('/api/scheduler/status').then(r => r.json());
      setStatus(s);
      if (s.currently_running) setRunning(true);
    } catch (err) {
      // silent — scheduler router might not be loaded yet
    } finally {
      setLoading(false);
    }
  }

  async function handleRun() {
    setRunning(true);
    setToast({ msg: 'Running fetch + analysis cycle...', color: 'info' });
    try {
      const res = await fetch('/api/scheduler/run', { method: 'POST' }).then(r => r.json());
      setToast({
        msg: `Completed! ${res.articles_fetched || 0} fetched, ${res.articles_new || 0} new, ${res.analyses_created || 0} analyses, ${res.alerts_created || 0} alerts`,
        color: 'success',
      });
    } catch (err) {
      setToast({ msg: 'Run failed', color: 'danger' });
    } finally {
      setRunning(false);
      loadStatus();
    }
  }

  async function handleStart() {
    try {
      const res = await fetch(`/api/scheduler/start?interval_minutes=${pollInterval}`, { method: 'POST' }).then(r => r.json());
      setToast({ msg: res.message, color: 'success' });
      loadStatus();
    } catch (err) {
      setToast({ msg: 'Failed to start scheduler', color: 'danger' });
    }
  }

  async function handleStop() {
    try {
      const res = await fetch('/api/scheduler/stop', { method: 'POST' }).then(r => r.json());
      setToast({ msg: res.message, color: 'success' });
      loadStatus();
    } catch (err) {
      setToast({ msg: 'Failed to stop scheduler', color: 'danger' });
    }
  }

  function formatLastRun(iso: string | null): string {
    if (!iso) return 'Never';
    const d = new Date(iso);
    const now = new Date();
    const diff = Math.floor((now.getTime() - d.getTime()) / 1000);
    if (diff < 60) return `${diff}s ago`;
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    return d.toLocaleString();
  }

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonButtons slot="start">
            <IonMenuButton />
          </IonButtons>
          <IonTitle>News Scheduler</IonTitle>
        </IonToolbar>
      </IonHeader>

      <IonContent>
        {loading ? (
          <div style={{ padding: 40, textAlign: 'center' }}>
            <IonSpinner />
          </div>
        ) : (
          <>
            {/* Status Cards */}
            <div style={{ display: 'flex', gap: 12, padding: 16 }}>
              <IonCard style={{ flex: 1, margin: 0 }}>
                <IonCardContent style={{ textAlign: 'center' }}>
                  <IonIcon
                    icon={status?.active ? checkmarkCircleOutline : alertCircleOutline}
                    size="large"
                    color={status?.active ? 'success' : 'medium'}
                  />
                  <IonText>
                    <p>{status?.active ? 'Active' : 'Inactive'}</p>
                  </IonText>
                </IonCardContent>
              </IonCard>
              <IonCard style={{ flex: 1, margin: 0 }}>
                <IonCardContent style={{ textAlign: 'center' }}>
                  <IonIcon icon={timeOutline} size="large" color="primary" />
                  <IonText>
                    <p>{formatLastRun(status?.last_run || null)}</p>
                  </IonText>
                </IonCardContent>
              </IonCard>
              <IonCard style={{ flex: 1, margin: 0 }}>
                <IonCardContent style={{ textAlign: 'center' }}>
                  <IonIcon icon={analyticsOutline} size="large" color="tertiary" />
                  <IonText>
                    <p>{status?.total_runs || 0} runs</p>
                  </IonText>
                </IonCardContent>
              </IonCard>
            </div>

            {/* Controls */}
            <IonCard style={{ margin: 16 }}>
              <IonCardHeader>
                <IonCardTitle>Controls</IonCardTitle>
              </IonCardHeader>
              <IonCardContent style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <IonButton
                  expand="block"
                  onClick={handleRun}
                  disabled={running}
                  color={running ? 'medium' : 'primary'}
                >
                  <IonIcon icon={refreshOutline} slot="start" />
                  {running ? 'Running...' : 'Run Now (Manual Fetch)'}
                </IonButton>

                <div style={{ display: 'flex', gap: 8 }}>
                  <IonButton
                    expand="block"
                    onClick={handleStart}
                    disabled={status?.active}
                    color="success"
                  >
                    <IonIcon icon={playOutline} slot="start" />
                    Start Auto
                  </IonButton>
                  <IonButton
                    expand="block"
                    onClick={handleStop}
                    disabled={!status?.active}
                    color="danger"
                  >
                    <IonIcon icon={stopOutline} slot="start" />
                    Stop
                  </IonButton>
                </div>
              </IonCardContent>
            </IonCard>

            {/* Info */}
            <IonCard style={{ margin: 16 }}>
              <IonCardHeader>
                <IonCardTitle>How It Works</IonCardTitle>
              </IonCardHeader>
              <IonCardContent>
                <p>The scheduler periodically fetches news articles for each tracked entity, analyzes them against their aspects, and generates alerts.</p>
                <ul style={{ marginTop: 12, paddingLeft: 20 }}>
                  <li>Search entity name + aliases via NewsAPI / Google News</li>
                  <li>Deduplicates by URL (skips already-processed articles)</li>
                  <li>Classifies relevance using semantic embeddings</li>
                  <li>Generates severity-tagged alerts</li>
                  <li>Interval configurable (min 5 min)</li>
                </ul>
                <p style={{ marginTop: 12, fontSize: '0.85em', color: '#888' }}>
                  Requires NEWS_API_KEY env var for live news fetching. Falls back to Google RSS if not set.
                </p>
              </IonCardContent>
            </IonCard>
          </>
        )}

        <IonToast
          isOpen={!!toast}
          message={toast?.msg || ''}
          color={toast?.color}
          duration={4000}
          onDidDismiss={() => setToast(null)}
        />
      </IonContent>
    </IonPage>
  );
};

export default SchedulerPage;
