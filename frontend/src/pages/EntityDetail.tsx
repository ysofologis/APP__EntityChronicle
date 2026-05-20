import React, { useEffect, useState } from 'react';
import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonContent,
  IonButtons,
  IonMenuButton,
  IonBackButton,
  IonCard,
  IonCardContent,
  IonCardHeader,
  IonCardTitle,
  IonList,
  IonItem,
  IonLabel,
  IonBadge,
  IonIcon,
  IonButton,
  IonModal,
  IonInput,
  IonSegment,
  IonSegmentButton,
  IonSpinner,
  IonToast,
  IonText,
  IonToggle,
  IonSelect,
  IonSelectOption,
  IonItemGroup,
  IonItemDivider,
  IonChip,
} from '@ionic/react';
import {
  alertCircleOutline,
  add,
  checkmarkCircleOutline,
  newspaperOutline,
  flashOutline,
  mailOutline,
  linkOutline,
  cloudDoneOutline,
  cloudOfflineOutline,
} from 'ionicons/icons';
import { useParams } from 'react-router-dom';
import { api } from '../services/api';
import type {
  Entity,
  Aspect,
  Alert,
  AnalysisWithNews,
  NotificationSettings,
  NotificationLog,
  Severity,
  WebhookType,
} from '../types';

const EntityDetail: React.FC = () => {
  const { id = '' } = useParams<{ id: string }>();
  const [entity, setEntity] = useState<Entity | null>(null);
  const [aspects, setAspects] = useState<Aspect[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [news, setNews] = useState<AnalysisWithNews[]>([]);
  const [activeTab, setActiveTab] = useState('alerts');
  const [loading, setLoading] = useState(true);
  const [showAspectModal, setShowAspectModal] = useState(false);
  const [showAnalyzeModal, setShowAnalyzeModal] = useState(false);
  const [aspectLabel, setAspectLabel] = useState('');
  const [aspectDesc, setAspectDesc] = useState('');
  const [aspectKw, setAspectKw] = useState('');
  const [analyzeText, setAnalyzeText] = useState('');
  const [toast, setToast] = useState<{ msg: string; color: string } | null>(null);

  // Notification state
  const [notifSettings, setNotifSettings] = useState<NotificationSettings | null>(null);
  const [notifLogs, setNotifLogs] = useState<NotificationLog[]>([]);
  const [showNotifModal, setShowNotifModal] = useState(false);
  const [notifSaving, setNotifSaving] = useState(false);
  const [notifEmailEnabled, setNotifEmailEnabled] = useState(false);
  const [notifEmailRecipients, setNotifEmailRecipients] = useState('');
  const [notifEmailSeverity, setNotifEmailSeverity] = useState<Severity>('info');
  const [notifWebhookEnabled, setNotifWebhookEnabled] = useState(false);
  const [notifWebhookUrl, setNotifWebhookUrl] = useState('');
  const [notifWebhookType, setNotifWebhookType] = useState<WebhookType>('generic');
  const [notifWebhookSeverity, setNotifWebhookSeverity] = useState<Severity>('info');
  const [notifTesting, setNotifTesting] = useState<'email' | 'webhook' | null>(null);

  useEffect(() => {
    loadAll();
  }, [id]);

  async function loadAll() {
    setLoading(true);
    try {
      const [ent, asp, alrt] = await Promise.all([
        api.getEntity(id),
        api.listAspects(id),
        api.getAlerts(id, { unread_only: false }),
      ]);
      setEntity(ent);
      setAspects(asp);
      setAlerts(alrt);
      // Load notification settings
      try {
        const settings = await api.getNotificationSettings(id);
        setNotifSettings(settings);
        if (settings) {
          setNotifEmailEnabled(settings.email_enabled);
          setNotifEmailRecipients(settings.email_recipients || '');
          setNotifEmailSeverity(settings.email_min_severity as Severity);
          setNotifWebhookEnabled(settings.webhook_enabled);
          setNotifWebhookUrl(settings.webhook_url || '');
          setNotifWebhookType(settings.webhook_type as WebhookType);
          setNotifWebhookSeverity(settings.webhook_min_severity as Severity);
        }
        const logs = await api.getNotificationLogs(id, { limit: 20 });
        setNotifLogs(logs);
      } catch {
        // Notifications may not be set up yet — not fatal
      }
    } catch (err) {
      console.error('Failed to load entity details', err);
      setToast({ msg: 'Failed to load data', color: 'danger' });
    } finally {
      setLoading(false);
    }
  }

  async function handleAddAspect() {
    if (!aspectLabel.trim()) return;
    try {
      await api.createAspect(id, {
        label: aspectLabel.trim(),
        description: aspectDesc.trim(),
        keywords: aspectKw.trim(),
      });
      setShowAspectModal(false);
      setAspectLabel('');
      setAspectDesc('');
      setAspectKw('');
      // Reload aspects
      const asp = await api.listAspects(id);
      setAspects(asp);
      setToast({ msg: 'Aspect added', color: 'success' });
    } catch (err) {
      setToast({ msg: 'Failed to add aspect', color: 'danger' });
    }
  }

  async function handleAnalyze() {
    if (!analyzeText.trim()) return;
    try {
      const result = await api.analyzeEntity(id, analyzeText.trim());
      setShowAnalyzeModal(false);
      setAnalyzeText('');
      await loadAll();
      setToast({ msg: `Analysis complete: ${result.analyses_count} matches`, color: 'success' });
    } catch (err) {
      setToast({ msg: 'Analysis failed', color: 'danger' });
    }
  }

  async function handleLoadNews() {
    try {
      const n = await api.getEntityNews(id, { limit: 20 });
      setNews(n);
      setActiveTab('news');
    } catch (err) {
      setToast({ msg: 'Failed to load news', color: 'danger' });
    }
  }

  async function handleMarkRead(alertId: string) {
    try {
      await api.markAlertRead(alertId);
      setAlerts(alerts.map(a => a.id === alertId ? { ...a, is_read: true } : a));
    } catch (err) {
      setToast({ msg: 'Failed to mark as read', color: 'danger' });
    }
  }

  async function handleSaveNotifications() {
    setNotifSaving(true);
    try {
      const payload = {
        entity_id: id,
        email_enabled: notifEmailEnabled,
        email_recipients: notifEmailRecipients,
        email_min_severity: notifEmailSeverity,
        webhook_enabled: notifWebhookEnabled,
        webhook_url: notifWebhookUrl,
        webhook_type: notifWebhookType,
        webhook_min_severity: notifWebhookSeverity,
      };
      const saved = await api.upsertNotificationSettings(id, payload);
      setNotifSettings(saved);
      setShowNotifModal(false);
      setToast({ msg: 'Notification settings saved', color: 'success' });
    } catch (err) {
      setToast({ msg: 'Failed to save notification settings', color: 'danger' });
    } finally {
      setNotifSaving(false);
    }
  }

  async function handleTestEmail() {
    setNotifTesting('email');
    try {
      const result = await api.testEmailNotification(id);
      if (result.status === 'sent') {
        setToast({ msg: 'Test email sent!', color: 'success' });
      } else {
        setToast({ msg: `Email test failed: ${result.error || 'unknown error'}`, color: 'danger' });
      }
    } catch (err) {
      setToast({ msg: 'Email test failed', color: 'danger' });
    } finally {
      setNotifTesting(null);
    }
  }

  async function handleTestWebhook() {
    setNotifTesting('webhook');
    try {
      const result = await api.testWebhookNotification(id);
      if (result.status === 'sent') {
        setToast({ msg: 'Test webhook sent!', color: 'success' });
      } else {
        setToast({ msg: `Webhook test failed: ${result.error || 'unknown error'}`, color: 'danger' });
      }
    } catch (err) {
      setToast({ msg: 'Webhook test failed', color: 'danger' });
    } finally {
      setNotifTesting(null);
    }
  }

  if (loading) {
    return (
      <IonPage>
        <IonContent style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <IonSpinner />
        </IonContent>
      </IonPage>
    );
  }

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonButtons slot="start">
            <IonBackButton defaultHref="/entities" />
          </IonButtons>
          <IonTitle>{entity?.name || 'Entity'}</IonTitle>
          <IonButtons slot="end">
            <IonButton onClick={() => setShowAnalyzeModal(true)}>
              <IonIcon icon={flashOutline} />
            </IonButton>
          </IonButtons>
        </IonToolbar>
      </IonHeader>

      <IonContent>
        {/* Summary Cards */}
        <div style={{ display: 'flex', gap: 12, padding: 16 }}>
          <IonCard button style={{ flex: 1, margin: 0 }} onClick={() => setActiveTab('alerts')}>
            <IonCardContent style={{ textAlign: 'center' }}>
              <IonIcon icon={alertCircleOutline} size="large" color={alerts.filter(a => !a.is_read).length > 0 ? 'danger' : 'medium'} />
              <IonText><p>{alerts.filter(a => !a.is_read).length} unread alerts</p></IonText>
            </IonCardContent>
          </IonCard>
          <IonCard button style={{ flex: 1, margin: 0 }} onClick={() => { handleLoadNews(); }}>
            <IonCardContent style={{ textAlign: 'center' }}>
              <IonIcon icon={newspaperOutline} size="large" color="primary" />
              <IonText><p>{news.length > 0 ? `${news.length} articles` : 'View news'}</p></IonText>
            </IonCardContent>
          </IonCard>
        </div>

        {/* Tabs */}
        <IonSegment value={activeTab} onIonChange={e => setActiveTab(e.detail.value as string || 'alerts')}>
          <IonSegmentButton value="alerts">
            <IonLabel>Alerts</IonLabel>
          </IonSegmentButton>
          <IonSegmentButton value="aspects">
            <IonLabel>Aspects</IonLabel>
          </IonSegmentButton>
          <IonSegmentButton value="news">
            <IonLabel>News</IonLabel>
          </IonSegmentButton>
          <IonSegmentButton value="notifications">
            <IonLabel>Notify</IonLabel>
          </IonSegmentButton>
        </IonSegment>

        {/* Alerts Tab */}
        {activeTab === 'alerts' && (
          <div style={{ padding: 16 }}>
            {alerts.length === 0 ? (
              <p style={{ color: '#666', textAlign: 'center' }}>No alerts yet. Analyze an article to generate alerts.</p>
            ) : (
              <IonList>
                {alerts.map(alert => (
                  <IonItem key={alert.id} style={{ opacity: alert.is_read ? 0.6 : 1 }}>
                    <IonIcon
                      icon={alertCircleOutline}
                      slot="start"
                      className={`alert-icon ${alert.severity}`}
                    />
                    <IonLabel>
                      <h2>{alert.title}</h2>
                      <p>Severity: {alert.severity} · {new Date(alert.created_at).toLocaleDateString()}</p>
                    </IonLabel>
                    {!alert.is_read && (
                      <IonButton fill="clear" slot="end" onClick={() => handleMarkRead(alert.id)}>
                        <IonIcon icon={checkmarkCircleOutline} color="success" />
                      </IonButton>
                    )}
                  </IonItem>
                ))}
              </IonList>
            )}
          </div>
        )}

        {/* Aspects Tab */}
        {activeTab === 'aspects' && (
          <div style={{ padding: 16 }}>
            <IonButton expand="block" fill="outline" onClick={() => setShowAspectModal(true)}>
              <IonIcon icon={add} slot="start" />
              Add Aspect
            </IonButton>
            {aspects.length === 0 ? (
              <p style={{ color: '#666', textAlign: 'center', marginTop: 16 }}>
                No aspects defined. Aspects define what you're monitoring for.
              </p>
            ) : (
              <IonList style={{ marginTop: 8 }}>
                {aspects.map(aspect => (
                  <IonCard key={aspect.id} style={{ margin: 0, marginTop: 8 }}>
                    <IonCardHeader>
                      <IonCardTitle>{aspect.label}</IonCardTitle>
                    </IonCardHeader>
                    <IonCardContent>
                      {aspect.description && <p>{aspect.description}</p>}
                      {aspect.keywords && (
                        <p style={{ fontSize: '0.85em', color: '#888', marginTop: 8 }}>
                          Keywords: {aspect.keywords}
                        </p>
                      )}
                    </IonCardContent>
                  </IonCard>
                ))}
              </IonList>
            )}
          </div>
        )}

        {/* News Tab */}
        {activeTab === 'news' && (
          <div style={{ padding: 16 }}>
            {news.length === 0 ? (
              <p style={{ color: '#666', textAlign: 'center' }}>
                No analyzed news yet. Go to Alerts tab and analyze an article.
              </p>
            ) : (
              <IonList>
                {news.map(item => (
                  <IonCard key={item.analysis.id} style={{ margin: 0, marginTop: 8 }}>
                    <IonCardHeader>
                      <IonCardTitle style={{ fontSize: '1rem' }}>
                        {item.news_item.title}
                      </IonCardTitle>
                      <p style={{ fontSize: '0.85em', color: '#888' }}>
                        {item.news_item.source} · {new Date(item.news_item.published_at).toLocaleDateString()}
                      </p>
                    </IonCardHeader>
                    <IonCardContent>
                      <IonBadge color={item.analysis.is_direct ? 'primary' : 'warning'}>
                        {item.analysis.is_direct ? 'Direct' : 'Indirect'}
                      </IonBadge>
                      <span style={{ marginLeft: 8, fontSize: '0.9em' }}>
                        Relevance: {(item.analysis.relevance_score * 100).toFixed(0)}%
                      </span>
                      <div className="relevance-bar">
                        <div
                          className="relevance-fill"
                          style={{ width: `${item.analysis.relevance_score * 100}%` }}
                        />
                      </div>
                      <p style={{ fontSize: '0.85em', color: '#aaa', marginTop: 8 }}>
                        {item.analysis.ai_reasoning}
                      </p>
                    </IonCardContent>
                  </IonCard>
                ))}
              </IonList>
            )}
          </div>
        )}

        {/* Notifications Tab */}
        {activeTab === 'notifications' && (
          <div style={{ padding: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
              <h3 style={{ margin: 0 }}>
                {notifSettings ? (
                  <IonChip color={notifSettings.email_enabled || notifSettings.webhook_enabled ? 'success' : 'medium'}>
                    <IonIcon icon={notifSettings.email_enabled || notifSettings.webhook_enabled ? cloudDoneOutline : cloudOfflineOutline} />
                    <IonLabel style={{ marginLeft: 4 }}>
                      {notifSettings.email_enabled || notifSettings.webhook_enabled ? 'Enabled' : 'Disabled'}
                    </IonLabel>
                  </IonChip>
                ) : 'Not configured'}
              </h3>
              <IonButton size="small" fill="outline" onClick={() => setShowNotifModal(true)}>
                {notifSettings ? 'Edit' : 'Configure'}
              </IonButton>
            </div>

            {notifSettings && (
              <IonList>
                <IonItemGroup>
                  <IonItemDivider>
                    <IonLabel>
                      <IonIcon icon={mailOutline} style={{ marginRight: 6 }} />
                      Email
                    </IonLabel>
                  </IonItemDivider>
                  <IonItem>
                    <IonLabel>Enabled</IonLabel>
                    <IonBadge color={notifSettings.email_enabled ? 'success' : 'medium'}>
                      {notifSettings.email_enabled ? 'Yes' : 'No'}
                    </IonBadge>
                  </IonItem>
                  {notifSettings.email_recipients && (
                    <IonItem>
                      <IonLabel>Recipients</IonLabel>
                      <IonLabel slot="end" style={{ fontSize: '0.85em', color: '#888' }}>
                        {notifSettings.email_recipients}
                      </IonLabel>
                    </IonItem>
                  )}
                  <IonItem>
                    <IonLabel>Min Severity</IonLabel>
                    <IonBadge color={notifSettings.email_min_severity === 'critical' ? 'danger' : notifSettings.email_min_severity === 'warning' ? 'warning' : 'primary'}>
                      {notifSettings.email_min_severity}
                    </IonBadge>
                  </IonItem>
                </IonItemGroup>

                <IonItemGroup style={{ marginTop: 12 }}>
                  <IonItemDivider>
                    <IonLabel>
                      <IonIcon icon={linkOutline} style={{ marginRight: 6 }} />
                      Webhook
                    </IonLabel>
                  </IonItemDivider>
                  <IonItem>
                    <IonLabel>Enabled</IonLabel>
                    <IonBadge color={notifSettings.webhook_enabled ? 'success' : 'medium'}>
                      {notifSettings.webhook_enabled ? 'Yes' : 'No'}
                    </IonBadge>
                  </IonItem>
                  {notifSettings.webhook_url && (
                    <IonItem>
                      <IonLabel>URL</IonLabel>
                      <IonLabel slot="end" style={{ fontSize: '0.75em', color: '#888', wordBreak: 'break-all', maxWidth: 180 }}>
                        {notifSettings.webhook_url}
                      </IonLabel>
                    </IonItem>
                  )}
                  <IonItem>
                    <IonLabel>Type</IonLabel>
                    <IonBadge color="primary">{notifSettings.webhook_type}</IonBadge>
                  </IonItem>
                  <IonItem>
                    <IonLabel>Min Severity</IonLabel>
                    <IonBadge color={notifSettings.webhook_min_severity === 'critical' ? 'danger' : notifSettings.webhook_min_severity === 'warning' ? 'warning' : 'primary'}>
                      {notifSettings.webhook_min_severity}
                    </IonBadge>
                  </IonItem>
                </IonItemGroup>
              </IonList>
            )}

            {/* Notification Log */}
            {notifLogs.length > 0 && (
              <div style={{ marginTop: 24 }}>
                <h4 style={{ color: '#666', marginBottom: 8 }}>Recent delivery log</h4>
                <IonList>
                  {notifLogs.slice(0, 10).map(log => (
                    <IonItem key={log.id} style={{ fontSize: '0.85em' }}>
                      <IonIcon
                        slot="start"
                        icon={log.status === 'sent' ? cloudDoneOutline : cloudOfflineOutline}
                        color={log.status === 'sent' ? 'success' : 'danger'}
                      />
                      <IonLabel>
                        <p>{log.channel.toUpperCase()} · {log.status} · {new Date(log.created_at).toLocaleString()}</p>
                        {log.last_error && <p style={{ color: 'red' }}>{log.last_error}</p>}
                      </IonLabel>
                    </IonItem>
                  ))}
                </IonList>
              </div>
            )}
          </div>
        )}

        {/* Add Aspect Modal */}
        <IonModal isOpen={showAspectModal} onDidDismiss={() => setShowAspectModal(false)}>
          <IonHeader>
            <IonToolbar>
              <IonTitle>Add Aspect</IonTitle>
              <IonButtons slot="end">
                <IonButton onClick={() => setShowAspectModal(false)}>Cancel</IonButton>
              </IonButtons>
            </IonToolbar>
          </IonHeader>
          <IonContent className="ion-padding">
            <IonInput
              label="Label"
              labelPlacement="stacked"
              placeholder="e.g. Supply Chain Risks"
              value={aspectLabel}
              onIonInput={e => setAspectLabel(e.detail.value || '')}
            />
            <IonInput
              label="Description"
              labelPlacement="stacked"
              placeholder="Describe what to monitor for"
              value={aspectDesc}
              onIonInput={e => setAspectDesc(e.detail.value || '')}
              style={{ marginTop: 16 }}
            />
            <IonInput
              label="Keywords (comma separated)"
              labelPlacement="stacked"
              placeholder="supply chain, shortage, factory, production"
              value={aspectKw}
              onIonInput={e => setAspectKw(e.detail.value || '')}
              style={{ marginTop: 16 }}
            />
            <IonButton expand="block" style={{ marginTop: 24 }} onClick={handleAddAspect}>
              Add Aspect
            </IonButton>
          </IonContent>
        </IonModal>

        {/* Analyze Modal */}
        <IonModal isOpen={showAnalyzeModal} onDidDismiss={() => setShowAnalyzeModal(false)}>
          <IonHeader>
            <IonToolbar>
              <IonTitle>Analyze Article</IonTitle>
              <IonButtons slot="end">
                <IonButton onClick={() => setShowAnalyzeModal(false)}>Cancel</IonButton>
              </IonButtons>
            </IonToolbar>
          </IonHeader>
          <IonContent className="ion-padding">
            <p style={{ marginBottom: 8 }}>
              Paste an article text below. The system will check for direct mentions of{' '}
              <strong>{entity?.name}</strong> and semantically classify relevance by aspect.
            </p>
            <IonInput
              label="Article Text"
              labelPlacement="stacked"
              placeholder="Paste headline and content..."
              value={analyzeText}
              onIonInput={e => setAnalyzeText(e.detail.value || '')}
              style={{ minHeight: 120 }}
            />
            <IonButton expand="block" style={{ marginTop: 24 }} onClick={handleAnalyze}>
              Analyze
            </IonButton>
          </IonContent>
        </IonModal>

        {/* Notification Settings Modal */}
        <IonModal isOpen={showNotifModal} onDidDismiss={() => setShowNotifModal(false)}>
          <IonHeader>
            <IonToolbar>
              <IonTitle>Notification Settings</IonTitle>
              <IonButtons slot="end">
                <IonButton onClick={() => setShowNotifModal(false)}>Cancel</IonButton>
              </IonButtons>
            </IonToolbar>
          </IonHeader>
          <IonContent className="ion-padding">
            <h3 style={{ display: 'flex', alignItems: 'center' }}>
              <IonIcon icon={mailOutline} style={{ marginRight: 8 }} />
              Email
            </h3>
            <IonItem>
              <IonLabel>Enable Email</IonLabel>
              <IonToggle
                checked={notifEmailEnabled}
                onIonChange={e => setNotifEmailEnabled(e.detail.checked)}
              />
            </IonItem>
            {notifEmailEnabled && (
              <>
                <IonInput
                  label="Recipients (comma-separated)"
                  labelPlacement="stacked"
                  placeholder="alice@example.com, bob@example.com"
                  value={notifEmailRecipients}
                  onIonInput={e => setNotifEmailRecipients(e.detail.value || '')}
                  style={{ marginTop: 8 }}
                />
                <IonItem>
                  <IonLabel>Min Severity</IonLabel>
                  <IonSelect
                    value={notifEmailSeverity}
                    onIonChange={e => setNotifEmailSeverity(e.detail.value as Severity)}
                  >
                    <IonSelectOption value="info">Info</IonSelectOption>
                    <IonSelectOption value="warning">Warning</IonSelectOption>
                    <IonSelectOption value="critical">Critical</IonSelectOption>
                  </IonSelect>
                </IonItem>
                <IonButton
                  expand="block"
                  fill="outline"
                  style={{ marginTop: 8 }}
                  disabled={!notifEmailRecipients || notifTesting !== null}
                  onClick={handleTestEmail}
                >
                  {notifTesting === 'email' ? <IonSpinner /> : 'Send Test Email'}
                </IonButton>
              </>
            )}

            <h3 style={{ display: 'flex', alignItems: 'center', marginTop: 24 }}>
              <IonIcon icon={linkOutline} style={{ marginRight: 8 }} />
              Webhook
            </h3>
            <IonItem>
              <IonLabel>Enable Webhook</IonLabel>
              <IonToggle
                checked={notifWebhookEnabled}
                onIonChange={e => setNotifWebhookEnabled(e.detail.checked)}
              />
            </IonItem>
            {notifWebhookEnabled && (
              <>
                <IonItem>
                  <IonLabel>Type</IonLabel>
                  <IonSelect
                    value={notifWebhookType}
                    onIonChange={e => setNotifWebhookType(e.detail.value as WebhookType)}
                  >
                    <IonSelectOption value="generic">Generic (POST JSON)</IonSelectOption>
                    <IonSelectOption value="slack">Slack</IonSelectOption>
                    <IonSelectOption value="discord">Discord</IonSelectOption>
                    <IonSelectOption value="teams">Microsoft Teams</IonSelectOption>
                  </IonSelect>
                </IonItem>
                <IonInput
                  label="Webhook URL"
                  labelPlacement="stacked"
                  placeholder="https://hooks.slack.com/services/..."
                  value={notifWebhookUrl}
                  onIonInput={e => setNotifWebhookUrl(e.detail.value || '')}
                  style={{ marginTop: 8 }}
                />
                <IonItem>
                  <IonLabel>Min Severity</IonLabel>
                  <IonSelect
                    value={notifWebhookSeverity}
                    onIonChange={e => setNotifWebhookSeverity(e.detail.value as Severity)}
                  >
                    <IonSelectOption value="info">Info</IonSelectOption>
                    <IonSelectOption value="warning">Warning</IonSelectOption>
                    <IonSelectOption value="critical">Critical</IonSelectOption>
                  </IonSelect>
                </IonItem>
                <IonButton
                  expand="block"
                  fill="outline"
                  style={{ marginTop: 8 }}
                  disabled={!notifWebhookUrl || notifTesting !== null}
                  onClick={handleTestWebhook}
                >
                  {notifTesting === 'webhook' ? <IonSpinner /> : 'Send Test Webhook'}
                </IonButton>
              </>
            )}

            <IonButton
              expand="block"
              style={{ marginTop: 32 }}
              disabled={notifSaving}
              onClick={handleSaveNotifications}
            >
              {notifSaving ? <IonSpinner /> : 'Save Settings'}
            </IonButton>
          </IonContent>
        </IonModal>

        <IonToast
          isOpen={!!toast}
          message={toast?.msg || ''}
          color={toast?.color}
          duration={3000}
          onDidDismiss={() => setToast(null)}
        />
      </IonContent>
    </IonPage>
  );
};

export default EntityDetail;
