/**
 * Configuration Panel Component
 * 
 * Allows users to:
 * - Add new Git repositories for ingestion
 * - View existing repositories
 * - Monitor ingestion progress
 * - Manage data sources
 */

import React, { useState, useEffect } from 'react';
import { Plus, RefreshCw, Trash2, CheckCircle, XCircle, Clock, AlertCircle } from 'lucide-react';
import { apiService } from '../../services/api';
import { Repository, IngestionJob, RepositoryConfig } from '../../types';
import { RepositoryForm } from './RepositoryForm';
import { IngestionProgress } from './IngestionProgress';

export const ConfigurationPanel: React.FC = () => {
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [jobs, setJobs] = useState<IngestionJob[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'repositories' | 'jobs'>('repositories');

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    // Refresh every 5 seconds if there are active jobs
    const hasActiveJobs = jobs.some(job => job.status === 'queued' || job.status === 'running');
    
    if (!hasActiveJobs) {
      return;
    }

    const interval = setInterval(() => {
      loadJobs();
    }, 5000);

    return () => clearInterval(interval);
  }, [jobs]);

  const loadData = async () => {
    setLoading(true);
    try {
      await Promise.all([loadRepositories(), loadJobs()]);
    } catch (err: any) {
      setError(err.message || 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const loadRepositories = async () => {
    try {
      const data = await apiService.listRepositories();
      setRepositories(data.repositories);
    } catch (err: any) {
      console.error('Failed to load repositories:', err);
    }
  };

  const loadJobs = async () => {
    try {
      const data = await apiService.listIngestionJobs(50);
      // Only update if jobs have actually changed
      setJobs(prevJobs => {
        const hasChanged = JSON.stringify(prevJobs) !== JSON.stringify(data.jobs);
        return hasChanged ? data.jobs : prevJobs;
      });
    } catch (err: any) {
      console.error('Failed to load jobs:', err);
    }
  };

  const handleSubmit = async (config: RepositoryConfig) => {
    try {
      const response = await apiService.ingestRepository(config);
      
      // Add new job to list
      const newJob: IngestionJob = {
        id: response.task_id,
        task_id: response.task_id,
        repo_url: config.repo_url,
        branch: config.branch || 'main',
        status: 'queued',
        progress: 0,
        total_files: 0,
        processed_files: 0,
        failed_files: 0,
        created_at: new Date().toISOString(),
      };
      
      setJobs([newJob, ...jobs]);
      setShowForm(false);
      setActiveTab('jobs');
      
      // Show success message
      alert(`Repository ingestion started!\nTask ID: ${response.task_id}`);
    } catch (err: any) {
      alert(`Failed to start ingestion: ${err.response?.data?.detail || err.message}`);
    }
  };

  const handleDelete = async (repoHash: string) => {
    if (!window.confirm('Are you sure you want to delete this repository and all its indexed documents?')) {
      return;
    }

    try {
      await apiService.deleteRepository(repoHash);
      await loadRepositories();
      alert('Repository deleted successfully');
    } catch (err: any) {
      alert(`Failed to delete repository: ${err.response?.data?.detail || err.message}`);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-5 h-5 text-green-500" />;
      case 'failed':
        return <XCircle className="w-5 h-5 text-red-500" />;
      case 'running':
        return <RefreshCw className="w-5 h-5 text-blue-500 animate-spin" />;
      case 'queued':
        return <Clock className="w-5 h-5 text-yellow-500" />;
      default:
        return <AlertCircle className="w-5 h-5 text-gray-500" />;
    }
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return 'Never';
    const date = new Date(dateString);
    return date.toLocaleString();
  };

  if (loading && repositories.length === 0) {
    return (
      <div className="flex items-center justify-center h-full">
        <RefreshCw className="w-8 h-8 animate-spin text-blue-500" />
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Data Source Configuration</h1>
            <p className="text-sm text-gray-600 mt-1">
              Manage Git repositories and monitor ingestion progress
            </p>
          </div>
          <button
            onClick={() => setShowForm(true)}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            <Plus className="w-5 h-5" />
            Add Repository
          </button>
        </div>

        {/* Tabs */}
        <div className="flex gap-4 mt-4 border-b border-gray-200">
          <button
            onClick={() => setActiveTab('repositories')}
            className={`px-4 py-2 font-medium transition-colors ${
              activeTab === 'repositories'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            Repositories ({repositories.length})
          </button>
          <button
            onClick={() => setActiveTab('jobs')}
            className={`px-4 py-2 font-medium transition-colors ${
              activeTab === 'jobs'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            Ingestion Jobs ({jobs.length})
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto p-6">
        {error && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
          </div>
        )}

        {/* Repositories Tab */}
        {activeTab === 'repositories' && (
          <div className="space-y-4">
            {repositories.length === 0 ? (
              <div className="text-center py-12">
                <AlertCircle className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-600">No repositories configured yet</p>
                <button
                  onClick={() => setShowForm(true)}
                  className="mt-4 text-blue-600 hover:text-blue-700 font-medium"
                >
                  Add your first repository
                </button>
              </div>
            ) : (
              repositories.map((repo) => (
                <div
                  key={repo.id}
                  className="bg-white rounded-lg border border-gray-200 p-6 hover:shadow-md transition-shadow"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        {repo.repo_url}
                      </h3>
                      <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <span className="text-gray-600">Branch:</span>
                          <span className="ml-2 font-medium text-gray-900">{repo.branch}</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Files:</span>
                          <span className="ml-2 font-medium text-gray-900">{repo.files_count}</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Target Paths:</span>
                          <span className="ml-2 font-medium text-gray-900">
                            {repo.target_paths.join(', ') || 'Root'}
                          </span>
                        </div>
                        <div>
                          <span className="text-gray-600">Last Indexed:</span>
                          <span className="ml-2 font-medium text-gray-900">
                            {formatDate(repo.last_indexed_at)}
                          </span>
                        </div>
                      </div>
                      {repo.last_commit_sha && (
                        <div className="mt-2 text-xs text-gray-500">
                          Commit: {repo.last_commit_sha.substring(0, 12)}
                        </div>
                      )}
                    </div>
                    <div className="flex gap-2 ml-4">
                      <button
                        onClick={() => handleDelete(repo.repo_hash)}
                        className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                        title="Delete repository"
                      >
                        <Trash2 className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* Jobs Tab */}
        {activeTab === 'jobs' && (
          <div className="space-y-4">
            {jobs.length === 0 ? (
              <div className="text-center py-12">
                <Clock className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-600">No ingestion jobs yet</p>
              </div>
            ) : (
              jobs.map((job) => (
                <IngestionProgress key={job.id} job={job} />
              ))
            )}
          </div>
        )}
      </div>

      {/* Repository Form Modal */}
      {showForm && (
        <RepositoryForm
          onSubmit={handleSubmit}
          onCancel={() => setShowForm(false)}
        />
      )}
    </div>
  );
};
