import React, { useState, useCallback, useRef, useEffect } from 'react';
import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonContent,
  IonSearchbar,
  IonButtons,
  IonMenuButton,
  IonList,
  IonItem,
  IonLabel,
  IonNote,
  IonBadge,
  IonIcon,
  IonChip,
  IonSpinner,
  IonText,
  IonSegment,
  IonSegmentButton,
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
} from '@ionic/react';
import { useNavigate } from 'react-router-dom';
import {
  businessOutline,
  newspaperOutline,
  alertCircleOutline,
  openOutline,
  checkmarkCircleOutline,
  filterOutline,
} from 'ionicons/icons';
import { api } from '../services/api';
import type {
  SearchResponse,
  SearchEntityResult,
  SearchNewsResult,
  SearchAlertResult,
} from '../types';

type Tab = 'all' | 'entities' | 'news' | 'alerts';

const SearchPage: React.FC = () => {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [tab, setTab] = useState<Tab>('all');
  const [results, setResults] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const searchbarRef = useRef<HTMLIonSearchbarElement>(null);

  useEffect(() => {
    setTimeout(() => searchbarRef.current?.setFocus(), 300);
  }, []);

  const doSearch = useCallback(async (q: string, type: Tab) => {
    const trimmed = q.trim();
    if (!trimmed) {
      setResults(null);
      return;
    }
    setLoading(true);
    try {
      const data = await api.search({ q: trimmed, type });
      setResults(data);
    } catch (err) {
      console.error('Search failed', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const onInput = useCallback(
    (e: CustomEvent) => {
      const val = (e.detail.value || '');
      setQuery(val);
      const trimmed = val.trim();
      if (searchTimer.current) clearTimeout(searchTimer.current);
      if (trimmed) {
        searchTimer.current = setTimeout(() => {
          doSearch(trimmed, tab);
        }, 400);
      } else {
        setResults(null);
      }
    },
    [tab, doSearch]
  );

  const onTabChange = useCallback(
    (e: CustomEvent) => {
      const newTab = e.detail.value as Tab;
      setTab(newTab);
      if (query.trim()) {
        doSearch(query.trim(), newTab);
      }
    },
    [query, doSearch]
  );

  const totalResults = results
    ? results.total_entities + results.total_news + results.total_alerts
    : 0;

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonButtons slot="start">
            <IonMenuButton />
          </IonButtons>
          <IonTitle>Search</IonTitle>
        </IonToolbar>
      </IonHeader>

      <IonContent>
        <div style={{ padding: 8 }}>
          <IonSearchbar
            ref={searchbarRef}
            value={query}
            onIonInput={onInput}
            placeholder="Search entities, news, alerts..."
            debounce={0}
            animated
            showClearButton="always"
          />
        </div>

        <IonSegment value={tab} onIonChange={onTabChange} style={{ padding: '0 8px' }}>
          <IonSegmentButton value="all">
            <IonLabel>All</IonLabel>
            {results && <IonBadge color="medium">{totalResults}</IonBadge>}
          </IonSegmentButton>
          <IonSegmentButton value="entities">
            <IonLabel>Entities</IonLabel>
            {results && results.total_entities > 0 && (
              <IonBadge color="primary">{results.total_entities}</IonBadge>
            )}
          </IonSegmentButton>
          <IonSegmentButton value="news">
            <IonLabel>News</IonLabel>
            {results && results.total_news > 0 && (
              <IonBadge color="tertiary">{results.total_news}</IonBadge>
            )}
          </IonSegmentButton>
          <IonSegmentButton value="alerts">
            <IonLabel>Alerts</IonLabel>
            {results && results.total_alerts > 0 && (
              <IonBadge color="warning">{results.total_alerts}</IonBadge>
            )}
          </IonSegmentButton>
        </IonSegment>

        {loading && (
          <div style={{ display: 'flex', justifyContent: 'center', padding: 32 }}>
            <IonSpinner />
          </div>
        )}

        {!loading && results && totalResults === 0 && (
          <div style={{ textAlign: 'center', padding: 48, color: '#999' }}>
            <IonText>No results found for "{results.query}"</IonText>
          </div>
        )}

        {!loading && !results && (
          <div style={{ textAlign: 'center', padding: 48, color: '#999' }}>
            <IonIcon icon={filterOutline} style={{ fontSize: 48, marginBottom: 16 }} />
            <IonText>
              <p>Type in the search bar to find entities, news articles, and alerts.</p>
            </IonText>
          </div>
        )}

        {!loading && results && totalResults > 0 && (
          <div style={{ padding: 8 }}>
            {tab === 'all' || tab === 'entities' ? (
              <EntityResults
                entities={results.entities}
                total={results.total_entities}
                onNavigate={(id) => navigate(`/entities/${id}`)}
                collapsed={tab === 'all'}
              />
            ) : null}

            {tab === 'all' || tab === 'news' ? (
              <NewsResults
                news={results.news}
                total={results.total_news}
                collapsed={tab === 'all'}
              />
            ) : null}

            {tab === 'all' || tab === 'alerts' ? (
              <AlertResults
                alerts={results.alerts}
                total={results.total_alerts}
                onMarkRead={(id) => {
                  api.markAlertRead(id).then(() => {
                    doSearch(query.trim(), tab);
                  });
                }}
                collapsed={tab === 'all'}
              />
            ) : null}
          </div>
        )}
      </IonContent>
    </IonPage>
  );
};

// ── Entity Results ──────────────────────────────────────────
const EntityResults: React.FC<{
  entities: SearchEntityResult[];
  total: number;
  onNavigate: (id: string) => void;
  collapsed?: boolean;
}> = ({ entities, total, onNavigate, collapsed }) => {
  const items = collapsed ? entities.slice(0, 10) : entities;
  return (
    <IonCard>
      <IonCardHeader>
        <IonCardTitle style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <IonIcon icon={businessOutline} />
          Entities
          <IonBadge color="primary">{total}</IonBadge>
        </IonCardTitle>
      </IonCardHeader>
      <IonCardContent style={{ padding: 0 }}>
        <IonList>
          {items.map((e) => (
            <IonItem key={e.id} button onClick={() => onNavigate(e.id)}>
              <IonLabel>
                <h2>{e.name}</h2>
                {e.aliases.length > 0 && <p>Aliases: {e.aliases.join(', ')}</p>}
              </IonLabel>
              <IonBadge color="tertiary" style={{ marginRight: 4 }}>
                {e.aspect_count} aspects
              </IonBadge>
              <IonBadge color="warning">{e.alert_count} alerts</IonBadge>
            </IonItem>
          ))}
        </IonList>
        {collapsed && total > 10 && (
          <IonNote style={{ display: 'block', textAlign: 'center', padding: 8 }}>
            + {total - 10} more (switch to Entities tab)
          </IonNote>
        )}
      </IonCardContent>
    </IonCard>
  );
};

// ── News Results ────────────────────────────────────────────
const NewsResults: React.FC<{
  news: SearchNewsResult[];
  total: number;
  collapsed?: boolean;
}> = ({ news, total, collapsed }) => {
  const items = collapsed ? news.slice(0, 10) : news;
  return (
    <IonCard>
      <IonCardHeader>
        <IonCardTitle style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <IonIcon icon={newspaperOutline} />
          News Articles
          <IonBadge color="tertiary">{total}</IonBadge>
        </IonCardTitle>
      </IonCardHeader>
      <IonCardContent style={{ padding: 0 }}>
        <IonList>
          {items.map((n) => (
            <IonItem
              key={n.id}
              button
              onClick={() => window.open(n.url, '_blank')}
              detail={false}
            >
              <IonLabel>
                <h2>{n.title}</h2>
                <p>
                  <IonIcon
                    icon={openOutline}
                    style={{ marginRight: 4, verticalAlign: 'middle' }}
                  />
                  {n.source}
                  {' · '}
                  {n.published_at
                    ? new Date(n.published_at).toLocaleDateString()
                    : 'Unknown date'}
                  {' · '}
                  {n.entity_mentions} entity mention
                  {n.entity_mentions !== 1 ? 's' : ''}
                </p>
                {n.content_snippet && (
                  <p style={{ fontSize: '0.85em', color: '#666', marginTop: 4 }}>
                    {n.content_snippet}
                  </p>
                )}
              </IonLabel>
            </IonItem>
          ))}
        </IonList>
        {collapsed && total > 10 && (
          <IonNote style={{ display: 'block', textAlign: 'center', padding: 8 }}>
            + {total - 10} more (switch to News tab)
          </IonNote>
        )}
      </IonCardContent>
    </IonCard>
  );
};

// ── Alert Results ───────────────────────────────────────────
const AlertResults: React.FC<{
  alerts: SearchAlertResult[];
  total: number;
  onMarkRead: (id: string) => void;
  collapsed?: boolean;
}> = ({ alerts, total, onMarkRead, collapsed }) => {
  const items = collapsed ? alerts.slice(0, 10) : alerts;
  return (
    <IonCard>
      <IonCardHeader>
        <IonCardTitle style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <IonIcon icon={alertCircleOutline} />
          Alerts
          <IonBadge color="warning">{total}</IonBadge>
        </IonCardTitle>
      </IonCardHeader>
      <IonCardContent style={{ padding: 0 }}>
        <IonList>
          {items.map((a) => (
            <IonItem
              key={a.id}
              detail={false}
              style={{ opacity: a.is_read ? 0.6 : 1 }}
            >
              <IonLabel>
                <h2>
                  {a.is_read ? (
                    <IonIcon
                      icon={checkmarkCircleOutline}
                      style={{
                        marginRight: 4,
                        verticalAlign: 'middle',
                        color: '#2dd36f',
                      }}
                    />
                  ) : null}
                  {a.title}
                </h2>
                <p>
                  <IonBadge
                    color={
                      a.severity === 'critical'
                        ? 'danger'
                        : a.severity === 'warning'
                          ? 'warning'
                          : 'medium'
                    }
                    style={{ marginRight: 8 }}
                  >
                    {a.severity}
                  </IonBadge>
                  {a.entity_name}
                  {' · '}
                  {a.created_at
                    ? new Date(a.created_at).toLocaleString()
                    : 'Unknown'}
                </p>
              </IonLabel>
              {!a.is_read && (
                <IonChip slot="end" outline onClick={() => onMarkRead(a.id)}>
                  Dismiss
                </IonChip>
              )}
            </IonItem>
          ))}
        </IonList>
        {collapsed && total > 10 && (
          <IonNote style={{ display: 'block', textAlign: 'center', padding: 8 }}>
            + {total - 10} more (switch to Alerts tab)
          </IonNote>
        )}
      </IonCardContent>
    </IonCard>
  );
};

export default SearchPage;
