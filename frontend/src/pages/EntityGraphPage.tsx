import React, { useEffect, useRef, useState } from 'react';
import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonContent,
  IonSpinner,
  IonSelect,
  IonSelectOption,
  IonItem,
  IonLabel,
  IonButtons,
  IonMenuButton,
  IonChip,
  IonText,
  IonNote,
  IonToggle,
} from '@ionic/react';
import { useNavigate } from 'react-router-dom';
import { Network } from 'vis-network';
import { api } from '../services/api';
import type { Entity } from '../types';

interface GraphNode {
  id: string;
  label: string;
  type: string;
  group: number;
  size: number;
  title: string;
  url?: string;
}

interface GraphEdge {
  source: string;
  target: string;
  type: string;
  weight: number;
  label: string;
  dashes: boolean;
  color: string;
}

interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  center_entity?: string;
}

const EntityGraphPage: React.FC = () => {
  const containerRef = useRef<HTMLDivElement>(null);
  const networkRef = useRef<Network | null>(null);
  const [entities, setEntities] = useState<Entity[]>([]);
  const [selectedEntityId, setSelectedEntityId] = useState<string>('');
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState<'entity' | 'full'>('full');
  const [showLabels, setShowLabels] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    loadEntities();
  }, []);

  useEffect(() => {
    if (selectedEntityId) {
      loadEntityGraph(selectedEntityId);
    }
  }, [selectedEntityId]);

  useEffect(() => {
    if (mode === 'full') {
      loadFullGraph();
    }
  }, [mode]);

  useEffect(() => {
    if (graphData && containerRef.current) {
      renderGraph();
    }
  }, [graphData, showLabels]);

  async function loadEntities() {
    try {
      const list = await api.listEntities();
      setEntities(list);
      if (list.length > 0 && !selectedEntityId) {
        setSelectedEntityId(list[0].id);
      }
    } catch (err) {
      console.error('Failed to load entities', err);
    }
  }

  async function loadEntityGraph(entityId: string) {
    setLoading(true);
    try {
      const data = await api.getEntityGraph(entityId);
      setGraphData(data);
    } catch (err) {
      console.error('Failed to load entity graph', err);
    } finally {
      setLoading(false);
    }
  }

  async function loadFullGraph() {
    setLoading(true);
    try {
      const data = await api.getFullGraph();
      setGraphData(data);
    } catch (err) {
      console.error('Failed to load full graph', err);
    } finally {
      setLoading(false);
    }
  }

  function renderGraph() {
    if (!graphData || !containerRef.current) return;

    // Convert our data to vis-network format using plain objects
    // vis-network v10 expects: group as string, shape as string, etc.
    const visNodes = graphData.nodes.map((n) => ({
      id: n.id,
      label: showLabels ? n.label : '',
      title: n.title,
      size: n.size,
      group: n.type === 'entity' ? 'entity' : 'article',
      shape: n.type === 'entity' ? 'hexagon' : 'box' as string,
      color: n.type === 'entity'
        ? { background: '#3880ff', border: '#2a5db0' }
        : { background: '#f4f5f8', border: '#92949c' },
      font: {
        color: n.type === 'entity' ? '#fff' : '#000',
        size: n.type === 'entity' ? 14 : 11,
        face: 'system-ui, sans-serif' as string,
      },
      borderWidth: 2,
    }));

    const visEdges = graphData.edges.map((e) => ({
      from: e.source,
      to: e.target,
      label: showLabels ? e.label : '',
      color: {
        color: e.color,
        highlight: e.color,
        opacity: 0.3 + e.weight * 0.7,
      },
      width: 1 + e.weight * 3,
      dashes: e.dashes,
      smooth: { enabled: true, type: 'curvedCW', roundness: 0.15 },
      font: {
        size: 10,
        face: 'system-ui, sans-serif',
        color: '#666',
        strokeWidth: 2,
        strokeColor: '#ffffff',
      },
    }));

    const options = {
      physics: {
        solver: 'forceAtlas2Based' as string,
        forceAtlas2Based: {
          gravitationalConstant: -60,
          centralGravity: 0.005,
          springLength: 200,
          springConstant: 0.02,
          damping: 0.4,
        },
        stabilization: { iterations: 150 },
        maxVelocity: 30,
      },
      layout: {
        improvedLayout: true,
      },
      interaction: {
        hover: true,
        tooltipDelay: 200,
        navigationButtons: true,
        keyboard: true,
      },
      groups: {
        entity: {
          shape: 'hexagon' as string,
          color: { background: '#3880ff', border: '#2a5db0' },
        },
        article: {
          shape: 'box' as string,
          color: { background: '#f4f5f8', border: '#92949c' },
        },
      },
      edges: {
        smooth: { enabled: true, type: 'curvedCW', roundness: 0.15 },
      },
    };

    const network = new Network(containerRef.current, { nodes: visNodes, edges: visEdges }, options);
    networkRef.current = network;

    // Click handler: entity → navigate, article → open URL
    network.on('click', (params: any) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        const node = graphData.nodes.find((n) => n.id === nodeId);
        if (node) {
          if (node.type === 'entity') {
            const entityId = nodeId.replace('entity-', '');
            navigate(`/entities/${entityId}`);
          } else if (node.url) {
            window.open(node.url, '_blank');
          }
        }
      }
    });
  }

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonButtons slot="start">
            <IonMenuButton />
          </IonButtons>
          <IonTitle>Entity Graph</IonTitle>
        </IonToolbar>
      </IonHeader>

      <IonContent>
        {/* Controls */}
        <div style={{ padding: 8, display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
          <IonItem style={{ flex: '1 1 200px' }}>
            <IonLabel>Mode</IonLabel>
            <IonSelect
              value={mode}
              onIonChange={(e) => setMode(e.detail.value)}
              interface="action-sheet"
            >
              <IonSelectOption value="full">Full Graph</IonSelectOption>
              <IonSelectOption value="entity">Per Entity</IonSelectOption>
            </IonSelect>
          </IonItem>

          {mode === 'entity' && (
            <IonItem style={{ flex: '1 1 200px' }}>
              <IonLabel>Entity</IonLabel>
              <IonSelect
                value={selectedEntityId}
                onIonChange={(e) => setSelectedEntityId(e.detail.value)}
                interface="action-sheet"
              >
                {entities.map((e) => (
                  <IonSelectOption key={e.id} value={e.id}>
                    {e.name}
                  </IonSelectOption>
                ))}
              </IonSelect>
            </IonItem>
          )}

          <IonItem style={{ flex: '0 0 auto' }}>
            <IonLabel>Labels</IonLabel>
            <IonToggle
              checked={showLabels}
              onIonChange={(e) => setShowLabels(e.detail.checked)}
            />
          </IonItem>

          <IonChip color="primary">
            <IonLabel>
              {graphData
                ? `${graphData.nodes.length} nodes · ${graphData.edges.length} edges`
                : '—'}
            </IonLabel>
          </IonChip>

          <IonNote>
            {mode === 'entity' && graphData?.center_entity
              ? `Centered on: ${graphData.center_entity}`
              : 'All entities & articles'}
          </IonNote>
        </div>

        {/* Legend */}
        <div style={{ padding: '0 12px 8px', display: 'flex', gap: 16, fontSize: '0.8em', color: '#666' }}>
          <span>● <strong style={{ color: '#3880ff' }}>Entity</strong></span>
          <span>■ <strong style={{ color: '#92949c' }}>Article</strong></span>
          <span style={{ color: '#2dd36f' }}>━━ Direct mention</span>
          <span style={{ color: '#ffc409' }}>┅┅ Indirect connection</span>
        </div>

        {/* Graph Container */}
        <div
          ref={containerRef}
          style={{
            width: '100%',
            height: 'calc(100vh - 220px)',
            border: '1px solid #e0e0e0',
            background: '#fafafa',
            position: 'relative',
          }}
        >
          {loading && (
            <div
              style={{
                position: 'absolute',
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: 'rgba(255,255,255,0.7)',
                zIndex: 10,
              }}
            >
              <IonSpinner />
            </div>
          )}
          {!graphData && !loading && (
            <div
              style={{
                position: 'absolute',
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <IonText color="medium">Select an entity or switch to full graph mode</IonText>
            </div>
          )}
        </div>
      </IonContent>
    </IonPage>
  );
};

export default EntityGraphPage;
