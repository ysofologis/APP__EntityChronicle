import React, { useEffect, useState } from 'react';
import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonContent,
  IonList,
  IonItem,
  IonLabel,
  IonButton,
  IonInput,
  IonModal,
  IonSpinner,
  IonToast,
  IonIcon,
  IonFab,
  IonFabButton,
  IonSearchbar,
  IonMenuButton,
  IonButtons,
} from '@ionic/react';
import { useNavigate } from 'react-router-dom';
import { add, createOutline, trashOutline } from 'ionicons/icons';
import { api } from '../services/api';
import type { Entity } from '../types';

const EntityList: React.FC = () => {
  const navigate = useNavigate();
  const [entities, setEntities] = useState<Entity[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [name, setName] = useState('');
  const [aliases, setAliases] = useState('');
  const [search, setSearch] = useState('');
  const [toast, setToast] = useState<{ msg: string; color: string } | null>(null);

  useEffect(() => {
    loadEntities();
  }, []);

  async function loadEntities() {
    try {
      const list = await api.listEntities();
      setEntities(list);
    } catch (err) {
      console.error('Failed to load entities', err);
      setToast({ msg: 'Failed to load entities', color: 'danger' });
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate() {
    if (!name.trim()) return;
    try {
      const entity = await api.createEntity(name.trim(), aliases.trim());
      setEntities([...entities, entity]);
      setShowModal(false);
      setName('');
      setAliases('');
      setToast({ msg: `Created ${entity.name}`, color: 'success' });
    } catch (err) {
      setToast({ msg: 'Failed to create entity', color: 'danger' });
    }
  }

  async function handleDelete(id: string, e: React.MouseEvent) {
    e.stopPropagation();
    try {
      await api.deleteEntity(id);
      setEntities(entities.filter(en => en.id !== id));
      setToast({ msg: 'Entity deleted', color: 'success' });
    } catch (err) {
      setToast({ msg: 'Failed to delete', color: 'danger' });
    }
  }

  const filtered = entities.filter(en =>
    en.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonButtons slot="start">
            <IonMenuButton />
          </IonButtons>
          <IonTitle>Tracked Entities</IonTitle>
        </IonToolbar>
        <IonToolbar>
          <IonSearchbar
            value={search}
            onIonInput={e => setSearch(e.detail.value || '')}
            placeholder="Search entities..."
          />
        </IonToolbar>
      </IonHeader>

      <IonContent>
        {loading ? (
          <div style={{ padding: 40, textAlign: 'center' }}>
            <IonSpinner />
          </div>
        ) : filtered.length === 0 ? (
          <div style={{ padding: 40, textAlign: 'center', color: '#666' }}>
            {search ? 'No matching entities' : 'No entities yet. Tap + to add one.'}
          </div>
        ) : (
          <IonList>
            {filtered.map(entity => (
              <IonItem
                key={entity.id}
                button
                onClick={() => navigate(`/entities/${entity.id}`)}
                className="entity-card"
              >
                <IonLabel>
                  <h2>{entity.name}</h2>
                  {entity.aliases && (
                    <p>Aliases: {entity.aliases}</p>
                  )}
                </IonLabel>
                <IonButton
                  fill="clear"
                  color="danger"
                  slot="end"
                  onClick={e => handleDelete(entity.id, e)}
                >
                  <IonIcon icon={trashOutline} />
                </IonButton>
              </IonItem>
            ))}
          </IonList>
        )}

        {/* FAB */}
        <IonFab vertical="bottom" horizontal="end" slot="fixed">
          <IonFabButton onClick={() => setShowModal(true)}>
            <IonIcon icon={add} />
          </IonFabButton>
        </IonFab>

        {/* Create Modal */}
        <IonModal isOpen={showModal} onDidDismiss={() => setShowModal(false)}>
          <IonHeader>
            <IonToolbar>
              <IonTitle>New Entity</IonTitle>
              <IonButtons slot="end">
                <IonButton onClick={() => setShowModal(false)}>Cancel</IonButton>
              </IonButtons>
            </IonToolbar>
          </IonHeader>
          <IonContent className="ion-padding">
            <IonInput
              label="Entity Name"
              labelPlacement="stacked"
              placeholder="e.g. Nvidia"
              value={name}
              onIonInput={e => setName(e.detail.value || '')}
            />
            <IonInput
              label="Aliases (comma separated)"
              labelPlacement="stacked"
              placeholder="e.g. NVDA"
              value={aliases}
              onIonInput={e => setAliases(e.detail.value || '')}
              style={{ marginTop: 16 }}
            />
            <IonButton expand="block" style={{ marginTop: 24 }} onClick={handleCreate}>
              Create Entity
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

export default EntityList;
