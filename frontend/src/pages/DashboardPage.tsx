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
  IonCardSubtitle,
  IonSpinner,
  IonIcon,
  IonChip,
  IonLabel,
  IonButtons,
  IonMenuButton,
  IonText,
  IonBadge,
  IonList,
  IonItem,
} from '@ionic/react';
import {
  peopleOutline,
  newspaperOutline,
  analyticsOutline,
  alertCircleOutline,
  checkmarkCircleOutline,
  timeOutline,
  linkOutline,
  openOutline,
} from 'ionicons/icons';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';
import type { DashboardStats, RecentActivityItem, RecentAlertItem } from '../types';

const DashboardPage: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [activities, setActivities] = useState<RecentActivityItem[]>([]);
  const [recentAlerts, setRecentAlerts] = useState<RecentAlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    loadDashboard();
  }, []);

  async function loadDashboard() {
    try {
      const [s, a, al] = await Promise.all([
        api.getDashboardStats(),
        api.getRecentActivity(10),
        api.getRecentAlerts(10),
      ]);
      setStats(s);
      setActivities(a);
      setRecentAlerts(al);
    } catch (err) {
      console.error('Dashboard load failed', err);
    } finally {
      setLoading(false);
    }
  }

  function severityColor(severity: string): string {
    switch (severity) {
      case 'critical': return 'danger';
      case 'warning': return 'warning';
      default: return 'medium';
    }
  }

  function timeAgo(iso: string): string {
    const diff = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
    if (diff < 60) return `${diff}s ago`;
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return `${Math.floor(diff / 86400)}d ago`;
  }

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonButtons slot="start">
            <IonMenuButton />
          </IonButtons>
          <IonTitle>Dashboard</IonTitle>
        </IonToolbar>
      </IonHeader>

      <IonContent>
        {loading ? (
          <div style={{ padding: 40, textAlign: 'center' }}>
            <IonSpinner />
          </div>
        ) : (
          <>
            {/* Stats Cards Row */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, padding: 16 }}>
              <IonCard style={{ flex: '1 1 160px', margin: 0 }}>
                <IonCardContent style={{ textAlign: 'center' }}>
                  <IonIcon icon={peopleOutline} size="large" color="primary" />
                  <IonText><h2>{stats?.entities ?? 0}</h2></IonText>
                  <IonText color="medium"><p>Entities</p></IonText>
                </IonCardContent>
              </IonCard>
              <IonCard style={{ flex: '1 1 160px', margin: 0 }}>
                <IonCardContent style={{ textAlign: 'center' }}>
                  <IonIcon icon={newspaperOutline} size="large" color="tertiary" />
                  <IonText><h2>{stats?.news_items ?? 0}</h2></IonText>
                  <IonText color="medium"><p>Articles</p></IonText>
                  <IonText color="medium" style={{ fontSize: '0.75em' }}>
                    <p>(+{stats?.news_last_24h ?? 0} today)</p>
                  </IonText>
                </IonCardContent>
              </IonCard>
              <IonCard style={{ flex: '1 1 160px', margin: 0 }}>
                <IonCardContent style={{ textAlign: 'center' }}>
                  <IonIcon icon={analyticsOutline} size="large" color="secondary" />
                  <IonText><h2>{stats?.analyses ?? 0}</h2></IonText>
                  <IonText color="medium"><p>Analyses</p></IonText>
                </IonCardContent>
              </IonCard>
              <IonCard style={{ flex: '1 1 160px', margin: 0 }}>
                <IonCardContent style={{ textAlign: 'center' }}>
                  <IonIcon icon={alertCircleOutline} size="large" color="danger" />
                  <IonText><h2>{stats?.alerts ?? 0}</h2></IonText>
                  <IonText color="medium"><p>Alerts</p></IonText>
                  {stats && stats.alerts_unread > 0 && (
                    <IonBadge color="danger">{stats.alerts_unread}</IonBadge>
                  )}
                </IonCardContent>
              </IonCard>
            </div>

            {/* Severity Breakdown */}
            {stats && stats.severity_breakdown && Object.keys(stats.severity_breakdown).length > 0 && (
              <IonCard style={{ margin: 16, marginTop: 0 }}>
                <IonCardHeader>
                  <IonCardTitle>Alert Severity</IonCardTitle>
                </IonCardHeader>
                <IonCardContent style={{ display: 'flex', gap: 8 }}>
                  {Object.entries(stats.severity_breakdown).map(([sev, cnt]) => (
                    <IonChip key={sev} color={severityColor(sev)}>
                      <IonLabel>{sev}: {cnt}</IonLabel>
                    </IonChip>
                  ))}
                </IonCardContent>
              </IonCard>
            )}

            {/* Two-column layout */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, padding: 16, paddingTop: 0 }}>
              {/* Recent Alerts */}
              <IonCard style={{ flex: '1 1 45%', margin: 0 }}>
                <IonCardHeader>
                  <IonCardTitle>Recent Alerts</IonCardTitle>
                  <IonCardSubtitle>Last 10 across all entities</IonCardSubtitle>
                </IonCardHeader>
                <IonCardContent>
                  {recentAlerts.length === 0 ? (
                    <IonText color="medium"><p>No alerts yet</p></IonText>
                  ) : (
                    <IonList lines="full">
                      {recentAlerts.map((alert) => (
                        <IonItem
                          key={alert.id}
                          button
                          detail={false}
                          onClick={() => navigate(`/entities/${alert.entity_name}`)}
                          style={{ cursor: 'pointer' }}
                        >
                          <IonIcon
                            icon={alertCircleOutline}
                            slot="start"
                            color={severityColor(alert.severity)}
                          />
                          <IonLabel>
                            <h3>{alert.title}</h3>
                            <p>
                              {alert.entity_name} · {timeAgo(alert.created_at)}
                              {alert.is_read ? '' : ' · New'}
                            </p>
                          </IonLabel>
                          <IonChip slot="end" color={severityColor(alert.severity)}>
                            <IonLabel>{alert.severity}</IonLabel>
                          </IonChip>
                        </IonItem>
                      ))}
                    </IonList>
                  )}
                </IonCardContent>
              </IonCard>

              {/* Recent Activity */}
              <IonCard style={{ flex: '1 1 45%', margin: 0 }}>
                <IonCardHeader>
                  <IonCardTitle>Recent Activity</IonCardTitle>
                  <IonCardSubtitle>Latest analysis results</IonCardSubtitle>
                </IonCardHeader>
                <IonCardContent>
                  {activities.length === 0 ? (
                    <IonText color="medium"><p>No activity yet</p></IonText>
                  ) : (
                    <IonList lines="full">
                      {activities.map((act) => (
                        <IonItem key={act.analysis_id}>
                          <IonIcon
                            icon={act.is_direct ? checkmarkCircleOutline : linkOutline}
                            slot="start"
                            color={act.is_direct ? 'success' : 'warning'}
                          />
                          <IonLabel>
                            <h3>{act.news_item.title}</h3>
                            <p>
                              {act.entity_name} · {act.news_item.source} · {timeAgo(act.created_at)}
                            </p>
                            <p style={{ color: '#666' }}>
                              Score: {Math.round(act.relevance_score * 100)}%
                              {act.is_direct ? ' · Direct' : ' · Indirect'}
                            </p>
                          </IonLabel>
                          {act.news_item.url && (
                            <IonIcon
                              icon={openOutline}
                              slot="end"
                              color="medium"
                              onClick={() => window.open(act.news_item.url, '_blank')}
                              style={{ cursor: 'pointer' }}
                            />
                          )}
                        </IonItem>
                      ))}
                    </IonList>
                  )}
                </IonCardContent>
              </IonCard>
            </div>
          </>
        )}
      </IonContent>
    </IonPage>
  );
};

export default DashboardPage;
