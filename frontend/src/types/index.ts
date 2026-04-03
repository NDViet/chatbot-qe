/**
 * TypeScript type definitions for the application
 */

// Repository Configuration
export interface RepositoryConfig {
  repo_url: string;
  github_token?: string;
  target_paths?: string[];
  branch?: string;
  file_patterns?: string[];
  exclude_patterns?: string[];
  incremental?: boolean;
}

export interface Repository {
  id: string;
  repo_url: string;
  repo_hash: string;
  branch: string;
  target_paths: string[];
  last_commit_sha?: string;
  last_indexed_at?: string;
  files_count: number;
  is_active: boolean;
}

// Ingestion Job
export interface IngestionJob {
  id: string;
  task_id: string;
  repo_url: string;
  branch: string;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'up_to_date';
  progress: number;
  total_files: number;
  processed_files: number;
  failed_files: number;
  created_at: string;
  completed_at?: string;
  error_message?: string;
}

export interface IngestionResponse {
  task_id: string;
  status: string;
  message: string;
  repo_url: string;
}

export interface IngestionStatus {
  task_id: string;
  status: string;
  progress?: number;
  total?: number;
  result?: any;
  error?: string;
}

// Chat
export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: Source[];
  timestamp: Date;
  tokens_used?: number;
}

export interface Source {
  title: string;
  url: string;
  excerpt: string;
  relevance_score: number;
  category?: string;
  file_path?: string;
}

export interface Conversation {
  id: string;
  title: string;
  messages: Message[];
  created_at: Date;
  updated_at: Date;
}

export interface ChatRequest {
  query: string;
  conversation_id?: string;
  include_sources?: boolean;
}

export interface ChatResponse {
  response: string;
  sources: Source[];
  conversation_id: string;
  confidence: number;
  cached: boolean;
}

// API Response
export interface ApiError {
  detail: string;
}
