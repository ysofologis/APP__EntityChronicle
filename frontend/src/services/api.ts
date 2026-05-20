const API_BASE = '/api';
const HEALTH_URL = '/health';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {};
  // Don't set Content-Type for FormData (browser sets it with boundary)
  if (!(options?.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { ...headers, ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const errBody = await res.text().catch(() => '');
    throw new Error(`${res.status} ${res.statusText}: ${errBody}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  // ── Health ──────────────────────────────────────────────
  health: () => fetch(HEALTH_URL).then(r => r.json()),

  // ── Entities ────────────────────────────────────────────
  listEntities: () => request<import('../types').Entity[]>('/entities'),

  createEntity: (name: string, aliases: string) =>
    request<import('../types').Entity>('/entities', {
      method: 'POST',
      body: JSON.stringify({ name, aliases }),
    }),

  getEntity: (id: string) =>
    request<import('../types').Entity>(`/entities/${id}`),

  updateEntity: (id: string, data: { name?: string; aliases?: string }) =>
    request<import('../types').Entity>(`/entities/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  deleteEntity: (id: string) =>
    request<void>(`/entities/${id}`, { method: 'DELETE' }),

  // ── Aspects ─────────────────────────────────────────────
  listAspects: (entityId: string) =>
    request<import('../types').Aspect[]>(`/entities/${entityId}/aspects`),

  createAspect: (entityId: string, data: { label: string; description?: string; keywords?: string }) =>
    request<import('../types').Aspect>(`/entities/${entityId}/aspects`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateAspect: (aspectId: string, data: { label?: string; description?: string; keywords?: string; active?: boolean }) =>
    request<import('../types').Aspect>(`/aspects/${aspectId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  deleteAspect: (aspectId: string) =>
    request<void>(`/aspects/${aspectId}`, { method: 'DELETE' }),

  // ── Analysis ────────────────────────────────────────────
  analyzeArticle: (text: string, url?: string) =>
    request<import('../types').ArticleAnalysisResult>('/analyze/article', {
      method: 'POST',
      body: JSON.stringify({ text, url }),
    }),

  analyzeEntity: (entityId: string, text: string, url?: string) =>
    request<{ news_item_id: string; analyses_count: number }>(`/entities/${entityId}/analyze`, {
      method: 'POST',
      body: JSON.stringify({ text, url }),
    }),

  // ── News ────────────────────────────────────────────────
  getEntityNews: (entityId: string, params?: {
    aspect_ids?: string;
    min_relevance?: number;
    direct_only?: boolean;
    limit?: number;
    offset?: number;
  }) => {
    const qp = new URLSearchParams();
    if (params?.aspect_ids) qp.set('aspect_ids', params.aspect_ids);
    if (params?.min_relevance) qp.set('min_relevance', String(params.min_relevance));
    if (params?.direct_only) qp.set('direct_only', 'true');
    if (params?.limit) qp.set('limit', String(params.limit));
    if (params?.offset) qp.set('offset', String(params.offset));
    const qs = qp.toString();
    return request<import('../types').AnalysisWithNews[]>(
      `/entities/${entityId}/news${qs ? '?' + qs : ''}`
    );
  },

  // ── Alerts ──────────────────────────────────────────────
  getAlerts: (entityId: string, params?: { unread_only?: boolean; severity?: string; limit?: number; offset?: number }) => {
    const qp = new URLSearchParams();
    if (params?.unread_only) qp.set('unread_only', 'true');
    if (params?.severity) qp.set('severity', params.severity);
    if (params?.limit) qp.set('limit', String(params.limit));
    if (params?.offset) qp.set('offset', String(params.offset));
    const qs = qp.toString();
    return request<import('../types').Alert[]>(
      `/entities/${entityId}/alerts${qs ? '?' + qs : ''}`
    );
  },

  markAlertRead: (alertId: string) =>
    request<{ status: string }>(`/alerts/${alertId}/read`, { method: 'PATCH' }),

  markAllAlertsRead: (entityId: string) =>
    request<{ status: string }>('/alerts/read-all', {
      method: 'POST',
      body: JSON.stringify({ entity_id: entityId }),
    }),

  // ── Dashboard ───────────────────────────────────────────
  getDashboardStats: () =>
    request<import('../types').DashboardStats>('/dashboard/stats'),

  getRecentActivity: (limit?: number) =>
    request<import('../types').RecentActivityItem[]>(`/dashboard/recent-activity${limit ? `?limit=${limit}` : ''}`),

  getRecentAlerts: (limit?: number) =>
    request<import('../types').RecentAlertItem[]>(`/dashboard/recent-alerts${limit ? `?limit=${limit}` : ''}`),

  // ── Graph ───────────────────────────────────────────────
  getEntityGraph: (entityId: string) =>
    request<import('../types').EntityGraphResponse>(`/graph/entity/${entityId}`),

  getFullGraph: () =>
    request<import('../types').EntityGraphResponse>('/graph/full'),

  // ── Search ──────────────────────────────────────────────
  search: (params: {
    q: string;
    type?: string;
    severity?: string;
    unread?: boolean;
    from_date?: string;
    to_date?: string;
    limit?: number;
  }) => {
    const qp = new URLSearchParams();
    qp.set('q', params.q);
    if (params.type) qp.set('type', params.type);
    if (params.severity) qp.set('severity', params.severity);
    if (params.unread !== undefined) qp.set('unread', String(params.unread));
    if (params.from_date) qp.set('from_date', params.from_date);
    if (params.to_date) qp.set('to_date', params.to_date);
    if (params.limit) qp.set('limit', String(params.limit));
    return request<import('../types').SearchResponse>(`/search?${qp.toString()}`);
  },

  // ── Import ──────────────────────────────────────────────
  previewImport: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return request<import('../types').ImportPreviewResponse>('/import/preview', {
      method: 'POST',
      body: formData,
    });
  },

  importCsv: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return request<import('../types').ImportResultResponse>('/import/csv', {
      method: 'POST',
      body: formData,
    });
  },

  importJson: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return request<import('../types').ImportResultResponse>('/import/json', {
      method: 'POST',
      body: formData,
    });
  },

  // ── Notifications ───────────────────────────────────────────
  getNotificationSettings: (entityId: string) =>
    request<import('../types').NotificationSettings | null>(
      `/entities/${entityId}/notifications`
    ),

  upsertNotificationSettings: (
    entityId: string,
    data: import('../types').NotificationSettingsCreate
  ) =>
    request<import('../types').NotificationSettings>(
      `/entities/${entityId}/notifications`,
      { method: 'POST', body: JSON.stringify(data) }
    ),

  updateNotificationSettings: (
    entityId: string,
    data: import('../types').NotificationSettingsUpdate
  ) =>
    request<import('../types').NotificationSettings>(
      `/entities/${entityId}/notifications`,
      { method: 'PATCH', body: JSON.stringify(data) }
    ),

  deleteNotificationSettings: (entityId: string) =>
    request<{ status: string }>(`/entities/${entityId}/notifications`, {
      method: 'DELETE',
    }),

  testEmailNotification: (entityId: string) =>
    request<import('../types').NotificationSettingsTestResult>(
      `/entities/${entityId}/notifications/test-email`,
      { method: 'POST' }
    ),

  testWebhookNotification: (entityId: string) =>
    request<import('../types').NotificationSettingsTestResult>(
      `/entities/${entityId}/notifications/test-webhook`,
      { method: 'POST' }
    ),

  getNotificationLogs: (
    entityId: string,
    params?: { status?: string; limit?: number; offset?: number }
  ) => {
    const qp = new URLSearchParams();
    if (params?.status) qp.set('status', params.status);
    if (params?.limit) qp.set('limit', String(params.limit));
    if (params?.offset) qp.set('offset', String(params.offset));
    const qs = qp.toString();
    return request<import('../types').NotificationLog[]>(
      `/entities/${entityId}/notification-logs${qs ? '?' + qs : ''}`
    );
  },
};
