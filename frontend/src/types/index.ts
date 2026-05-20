export interface Entity {
  id: string;
  name: string;
  aliases: string;
  created_at: string;
  updated_at: string;
}

export interface Aspect {
  id: string;
  entity_id: string;
  label: string;
  description: string;
  keywords: string;
  active: boolean;
  created_at: string;
}

export interface NewsItem {
  id: string;
  title: string;
  source: string;
  url: string;
  content_snippet: string;
  published_at: string;
  created_at: string;
}

export interface AnalysisResult {
  id: string;
  news_item_id: string;
  entity_id: string;
  aspect_id: string;
  relevance_score: number;
  is_direct: boolean;
  ai_confidence: number;
  ai_reasoning: string;
  created_at: string;
}

export interface AnalysisWithNews {
  analysis: AnalysisResult;
  news_item: NewsItem;
}

export interface Alert {
  id: string;
  entity_id: string;
  aspect_id: string;
  analysis_id: string;
  title: string;
  severity: 'info' | 'warning' | 'critical';
  is_read: boolean;
  created_at: string;
}

export interface ClassifiedAspect {
  aspect_id: string;
  label: string;
  relevance_score: number;
  confidence: number;
  reasoning: string;
  entity_id?: string;
  entity_name?: string;
  is_direct?: boolean;
}

export interface IndirectConnection {
  aspect_id: string;
  label: string;
  relevance_score: number;
  confidence: number;
  reasoning: string;
  entity_id?: string;
  entity_name?: string;
  is_direct: boolean;
}

export interface ArticleAnalysisResult {
  aspects_classified: ClassifiedAspect[];
  indirect_connections: IndirectConnection[];
}

// ── Dashboard ──────────────────────────────────────────────
export interface DashboardStats {
  entities: number;
  news_items: number;
  analyses: number;
  alerts: number;
  alerts_unread: number;
  severity_breakdown: Record<string, number>;
  news_last_24h: number;
}

export interface RecentActivityItem {
  analysis_id: string;
  relevance_score: number;
  is_direct: boolean;
  ai_confidence: number;
  created_at: string;
  news_item: NewsItem;
  entity_name: string;
}

export interface RecentAlertItem {
  id: string;
  title: string;
  severity: 'info' | 'warning' | 'critical';
  is_read: boolean;
  created_at: string;
  entity_name: string;
}

// ── Graph ──────────────────────────────────────────────────
export interface GraphNode {
  id: string;
  label: string;
  type: string;
  group: number;
  size: number;
  title: string;
  url?: string;
}

export interface GraphEdge {
  source: string;
  target: string;
  type: string;
  weight: number;
  label: string;
  dashes: boolean;
  color: string;
}

export interface EntityGraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
  center_entity?: string;
}

// ── Search ──────────────────────────────────────────────────
export interface SearchEntityResult {
  id: string;
  name: string;
  aliases: string[];
  aspect_count: number;
  alert_count: number;
  updated_at: string | null;
}

export interface SearchNewsResult {
  id: string;
  title: string;
  source: string;
  url: string;
  content_snippet: string;
  published_at: string | null;
  entity_mentions: number;
}

export interface SearchAlertResult {
  id: string;
  title: string;
  severity: string;
  is_read: boolean;
  entity_id: string;
  entity_name: string;
  created_at: string | null;
}

export interface SearchResponse {
  query: string;
  total_entities: number;
  total_news: number;
  total_alerts: number;
  entities: SearchEntityResult[];
  news: SearchNewsResult[];
  alerts: SearchAlertResult[];
}

// ── Import ──────────────────────────────────────────────────
export interface ImportPreviewEntity {
  name: string;
  aliases: string;
  aspect_labels: string[];
  aspect_count: number;
}

export interface ImportPreview {
  total_entities: number;
  total_aspects: number;
  sample: ImportPreviewEntity[];
}

export interface ImportPreviewResponse {
  filename: string;
  format: string;
  preview: ImportPreview;
}

export interface ImportResultResponse {
  success: boolean;
  inserted_entities: number;
  inserted_aspects: number;
  total_entities_in_file: number;
  errors: string[];
}

// ── Notifications ───────────────────────────────────────────────
export type Severity = 'info' | 'warning' | 'critical';
export type WebhookType = 'generic' | 'slack' | 'discord' | 'teams';

export interface NotificationSettings {
  id: string;
  entity_id: string;
  email_enabled: boolean;
  email_recipients: string;
  email_min_severity: Severity;
  webhook_enabled: boolean;
  webhook_url: string;
  webhook_type: WebhookType;
  webhook_min_severity: Severity;
  created_at: string;
  updated_at: string;
}

export interface NotificationSettingsCreate {
  entity_id: string;
  email_enabled?: boolean;
  email_recipients?: string;
  email_min_severity?: Severity;
  webhook_enabled?: boolean;
  webhook_url?: string;
  webhook_type?: WebhookType;
  webhook_min_severity?: Severity;
}

export interface NotificationSettingsUpdate {
  email_enabled?: boolean;
  email_recipients?: string;
  email_min_severity?: Severity;
  webhook_enabled?: boolean;
  webhook_url?: string;
  webhook_type?: WebhookType;
  webhook_min_severity?: Severity;
}

export interface NotificationSettingsTestResult {
  channel: string;
  status: 'sent' | 'failed';
  error?: string;
}

export interface NotificationLog {
  id: string;
  alert_id: string | null;
  entity_id: string;
  channel: string;
  recipient: string;
  subject: string;
  payload: string;
  status: 'pending' | 'sent' | 'failed' | 'retrying';
  attempts: string;
  last_error: string;
  sent_at: string | null;
  created_at: string;
}
