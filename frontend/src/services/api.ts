/**
 * API service for backend communication
 */

import axios, { AxiosInstance } from 'axios';
import {
  RepositoryConfig,
  Repository,
  IngestionJob,
  IngestionResponse,
  IngestionStatus,
  ChatRequest,
  ChatResponse,
  Conversation,
} from '../types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

class ApiService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Add request interceptor for auth token if needed
    this.client.interceptors.request.use((config) => {
      const token = localStorage.getItem('auth_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });
  }

  // Repository Configuration APIs
  async ingestRepository(config: RepositoryConfig): Promise<IngestionResponse> {
    const response = await this.client.post('/api/v1/admin/ingest-repo', config);
    return response.data;
  }

  async getIngestionStatus(taskId: string): Promise<IngestionStatus> {
    const response = await this.client.get(`/api/v1/admin/ingestion-status/${taskId}`);
    return response.data;
  }

  async listRepositories(activeOnly: boolean = true): Promise<{ repositories: Repository[]; total: number }> {
    const response = await this.client.get('/api/v1/admin/repositories', {
      params: { active_only: activeOnly },
    });
    return response.data;
  }

  async listIngestionJobs(limit: number = 50, status?: string): Promise<{ jobs: IngestionJob[]; total: number }> {
    const response = await this.client.get('/api/v1/admin/ingestion-jobs', {
      params: { limit, status },
    });
    return response.data;
  }

  async deleteRepository(repoHash: string): Promise<{ status: string; message: string }> {
    const response = await this.client.delete(`/api/v1/admin/repository/${repoHash}`);
    return response.data;
  }

  // Chat APIs
  async sendMessage(request: ChatRequest): Promise<ChatResponse> {
    const response = await this.client.post('/api/v1/chat/query', request);
    return response.data;
  }

  async getConversationHistory(conversationId: string): Promise<{ messages: any[] }> {
    const response = await this.client.get(`/api/v1/chat/history/${conversationId}`);
    return response.data;
  }

  async listConversations(): Promise<{ conversations: Conversation[] }> {
    const response = await this.client.get('/api/v1/chat/conversations');
    return response.data;
  }

  async submitFeedback(messageId: string, rating: number, comment?: string): Promise<{ status: string }> {
    const response = await this.client.post('/api/v1/chat/feedback', {
      message_id: messageId,
      rating,
      comment,
    });
    return response.data;
  }

  // Health check
  async healthCheck(): Promise<{ status: string }> {
    const response = await this.client.get('/api/v1/health');
    return response.data;
  }
}

export const apiService = new ApiService();
