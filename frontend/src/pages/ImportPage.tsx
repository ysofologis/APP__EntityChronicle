import React, { useState, useRef } from 'react';
import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonContent,
  IonButtons,
  IonMenuButton,
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonButton,
  IonIcon,
  IonText,
  IonNote,
  IonSpinner,
  IonChip,
  IonLabel,
  IonBadge,
  IonItem,
  IonList,
  IonAlert,
  IonToast,
} from '@ionic/react';
import {
  cloudUploadOutline,
  documentTextOutline,
  checkmarkCircleOutline,
  closeCircleOutline,
  eyeOutline,
  downloadOutline,
  alertCircleOutline,
} from 'ionicons/icons';
import { api } from '../services/api';
import type {
  ImportPreviewResponse,
  ImportResultResponse,
} from '../types';

const ImportPage: React.FC = () => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ImportPreviewResponse | null>(null);
  const [importResult, setImportResult] = useState<ImportResultResponse | null>(null);
  const [loading, setLoading] = useState<'preview' | 'import' | null>(null);
  const [showConfirm, setShowConfirm] = useState(false);
  const [toast, setToast] = useState<{ message: string; color: string } | null>(null);

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] || null;
    setSelectedFile(file);
    setPreview(null);
    setImportResult(null);
  }

  async function handlePreview() {
    if (!selectedFile) return;
    setLoading('preview');
    try {
      const result = await api.previewImport(selectedFile);
      setPreview(result);
    } catch (err: any) {
      setToast({ message: `Preview failed: ${err.message}`, color: 'danger' });
    } finally {
      setLoading(null);
    }
  }

  async function handleImport() {
    if (!selectedFile || !preview) return;
    setShowConfirm(false);
    setLoading('import');
    try {
      const isJson = selectedFile.name.endsWith('.json');
      const result = isJson
        ? await api.importJson(selectedFile)
        : await api.importCsv(selectedFile);
      setImportResult(result);
      if (result.success) {
        setToast({
          message: `Imported ${result.inserted_entities} entities + ${result.inserted_aspects} aspects`,
          color: 'success',
        });
      }
    } catch (err: any) {
      setToast({ message: `Import failed: ${err.message}`, color: 'danger' });
    } finally {
      setLoading(null);
    }
  }

  function resetForm() {
    setSelectedFile(null);
    setPreview(null);
    setImportResult(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  }

  const format = selectedFile?.name.endsWith('.json') ? 'JSON' : 'CSV';

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonButtons slot="start">
            <IonMenuButton />
          </IonButtons>
          <IonTitle>Batch Import</IonTitle>
        </IonToolbar>
      </IonHeader>

      <IonContent>
        {/* Upload Area */}
        <IonCard>
          <IonCardHeader>
            <IonCardTitle style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <IonIcon icon={cloudUploadOutline} />
              Upload File
            </IonCardTitle>
          </IonCardHeader>
          <IonCardContent>
            <div
              style={{
                border: '2px dashed #ccc',
                borderRadius: 12,
                padding: 32,
                textAlign: 'center',
                cursor: 'pointer',
                background: selectedFile ? '#f0f8ff' : '#fafafa',
              }}
              onClick={() => fileInputRef.current?.click()}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const file = e.dataTransfer.files[0];
                if (file) {
                  setSelectedFile(file);
                  setPreview(null);
                  setImportResult(null);
                }
              }}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv,.json"
                style={{ display: 'none' }}
                onChange={handleFileChange}
              />
              <IonIcon
                icon={selectedFile ? documentTextOutline : cloudUploadOutline}
                style={{ fontSize: 48, color: selectedFile ? '#3880ff' : '#999' }}
              />
              <p>
                {selectedFile
                  ? `${selectedFile.name} (${(selectedFile.size / 1024).toFixed(1)} KB)`
                  : 'Drag & drop a CSV or JSON file here, or click to browse'}
              </p>
              <IonNote>
                CSV columns: name, aliases, aspect_label, aspect_description, aspect_keywords
                <br />
                JSON: array of {`{ name, aliases, aspects: [{ label, description, keywords }] }`}
              </IonNote>
            </div>

            {selectedFile && !preview && !importResult && (
              <div style={{ marginTop: 12, textAlign: 'center' }}>
                <IonButton onClick={handlePreview} disabled={loading === 'preview'}>
                  {loading === 'preview' ? <IonSpinner /> : <><IonIcon icon={eyeOutline} />&nbsp;Preview</>}
                </IonButton>
                <IonButton fill="clear" onClick={resetForm}>Cancel</IonButton>
              </div>
            )}
          </IonCardContent>
        </IonCard>

        {/* Preview */}
        {preview && !importResult && (
          <IonCard>
            <IonCardHeader>
              <IonCardTitle style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <IonIcon icon={eyeOutline} />
                Preview
                <IonBadge color="primary">{preview.preview.total_entities} entities</IonBadge>
                <IonBadge color="tertiary">{preview.preview.total_aspects} aspects</IonBadge>
              </IonCardTitle>
            </IonCardHeader>
            <IonCardContent>
              <IonText>
                <p>
                  Format: <strong>{format}</strong> · File: {preview.filename}
                </p>
              </IonText>

              <IonList>
                {preview.preview.sample.map((entity, i) => (
                  <IonItem key={i}>
                    <IonLabel>
                      <h2>{entity.name}</h2>
                      {entity.aliases && <p>Aliases: {entity.aliases}</p>}
                      <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                        {entity.aspect_labels.map((label, j) => (
                          <IonChip key={j} color="tertiary" style={{ margin: 0 }}>
                            {label}
                          </IonChip>
                        ))}
                      </div>
                    </IonLabel>
                    <IonBadge color="medium" slot="end">
                      {entity.aspect_count} aspect{entity.aspect_count !== 1 ? 's' : ''}
                    </IonBadge>
                  </IonItem>
                ))}
              </IonList>

              {preview.preview.sample.length < preview.preview.total_entities && (
                <IonNote style={{ display: 'block', textAlign: 'center', marginTop: 8 }}>
                  Showing sample of {preview.preview.sample.length} of {preview.preview.total_entities} entities
                </IonNote>
              )}

              <div style={{ marginTop: 12, textAlign: 'center' }}>
                <IonButton
                  color="success"
                  onClick={() => setShowConfirm(true)}
                  disabled={loading === 'import'}
                >
                  {loading === 'import' ? (
                    <IonSpinner />
                  ) : (
                    <><IonIcon icon={downloadOutline} />&nbsp;Import All</>
                  )}
                </IonButton>
                <IonButton fill="clear" onClick={resetForm}>Cancel</IonButton>
              </div>
            </IonCardContent>
          </IonCard>
        )}

        {/* Import Result */}
        {importResult && (
          <IonCard>
            <IonCardHeader>
              <IonCardTitle
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  color: importResult.success ? '#2dd36f' : '#eb445a',
                }}
              >
                <IonIcon icon={importResult.success ? checkmarkCircleOutline : closeCircleOutline} />
                {importResult.success ? 'Import Complete' : 'Import Failed'}
              </IonCardTitle>
            </IonCardHeader>
            <IonCardContent>
              {importResult.success ? (
                <>
                  <IonText>
                    <p>
                      Successfully imported <strong>{importResult.inserted_entities}</strong> entities
                      and <strong>{importResult.inserted_aspects}</strong> aspects
                      (from {importResult.total_entities_in_file} file entries).
                    </p>
                  </IonText>
                  {importResult.errors.length > 0 && (
                    <IonNote color="warning">
                      {importResult.errors.length} warnings (skipped entries)
                    </IonNote>
                  )}
                </>
              ) : (
                <IonText color="danger">
                  <p>Import failed. All changes rolled back.</p>
                  {importResult.errors.length > 0 && (
                    <ul>
                      {importResult.errors.map((err, i) => (
                        <li key={i}>{err}</li>
                      ))}
                    </ul>
                  )}
                </IonText>
              )}

              <div style={{ marginTop: 12, textAlign: 'center' }}>
                <IonButton onClick={resetForm}>
                  <IonIcon icon={cloudUploadOutline} />&nbsp;Import Another
                </IonButton>
              </div>
            </IonCardContent>
          </IonCard>
        )}

        {/* Confirm Alert */}
        <IonAlert
          isOpen={showConfirm}
          onDidDismiss={() => setShowConfirm(false)}
          header="Confirm Import"
          message={`This will import ${preview?.preview.total_entities} entities with ${preview?.preview.total_aspects} aspects. Duplicate names will be skipped (existing entities updated with new aspects). Continue?`}
          buttons={[
            { text: 'Cancel', role: 'cancel' },
            { text: 'Import', handler: handleImport },
          ]}
        />

        {/* Toast */}
        <IonToast
          isOpen={!!toast}
          message={toast?.message || ''}
          color={toast?.color}
          duration={4000}
          onDidDismiss={() => setToast(null)}
        />
      </IonContent>
    </IonPage>
  );
};

export default ImportPage;
