/**
 * Ingestion Progress Component
 * 
 * Displays real-time progress of repository ingestion
 */

import React, { useState, useEffect } from 'react';
import { CheckCircle, XCircle, RefreshCw, Clock, AlertCircle, ChevronDown, ChevronUp } from 'lucide-react';
import { apiService } from '../../services/api';
import { IngestionJob, IngestionStatus } from '../../types';

interface IngestionProgressProps {
  job: IngestionJob;
}

export const IngestionProgress: React.FC<IngestionProgressProps> = React.memo(({ job: initialJob }) => {
  const [job, setJob] = useState<IngestionJob>(initialJob);
  const [status, setStatus] = useState<IngestionStatus | null>(null);
  const [expanded, setExpanded] = useState(false);
  const [polling, setPolling] = useState(true);

  // Update internal state when prop changes
  useEffect(() => {
    setJob(initialJob);
  }, [initialJob]);

  useEffect(() => {
    // Poll for status if job is active
    if (job.status === 'queued' || job.status === 'running') {
      const interval = setInterval(async () => {
        try {
          const statusData = await apiService.getIngestionStatus(job.task_id);
          setStatus(statusData);
          
          // Update job status
          if (statusData.status !== job.status) {
            setJob({ ...job, status: statusData.status as any });
          }
          
          // Stop polling if completed or failed
          if (statusData.status === 'completed' || statusData.status === 'failed') {
            setPolling(false);
          }
        } catch (err) {
          console.error('Failed to fetch status:', err);
        }
      }, 3000);

      return () => clearInterval(interval);
    } else {
      setPolling(false);
    }
  }, [job.task_id, job.status]);

  const getStatusIcon = () => {
    switch (job.status) {
      case 'completed':
        return <CheckCircle className="w-5 h-5 text-green-500" />;
      case 'failed':
        return <XCircle className="w-5 h-5 text-red-500" />;
      case 'running':
        return <RefreshCw className="w-5 h-5 text-blue-500 animate-spin" />;
      case 'queued':
        return <Clock className="w-5 h-5 text-yellow-500" />;
      case 'up_to_date':
        return <CheckCircle className="w-5 h-5 text-gray-500" />;
      default:
        return <AlertCircle className="w-5 h-5 text-gray-500" />;
    }
  };

  const getStatusColor = () => {
    switch (job.status) {
      case 'completed':
        return 'bg-green-50 border-green-200';
      case 'failed':
        return 'bg-red-50 border-red-200';
      case 'running':
        return 'bg-blue-50 border-blue-200';
      case 'queued':
        return 'bg-yellow-50 border-yellow-200';
      default:
        return 'bg-gray-50 border-gray-200';
    }
  };

  const getProgressPercentage = () => {
    if (status?.progress !== undefined && status?.total !== undefined) {
      return Math.round((status.progress / status.total) * 100);
    }
    return job.progress || 0;
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString();
  };

  const progressPercentage = getProgressPercentage();

  return (
    <div className={`rounded-lg border p-4 ${getStatusColor()}`}>
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-start gap-3 flex-1">
          <div className="mt-1">{getStatusIcon()}</div>
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-gray-900 truncate">{job.repo_url}</h3>
            <p className="text-sm text-gray-600 mt-1">
              Branch: {job.branch} • Created: {formatDate(job.created_at)}
            </p>
          </div>
        </div>
        <button
          onClick={() => setExpanded(!expanded)}
          className="p-1 hover:bg-white rounded transition-colors"
        >
          {expanded ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
        </button>
      </div>

      {/* Progress Bar */}
      {(job.status === 'running' || job.status === 'queued') && (
        <div className="mt-4">
          <div className="flex items-center justify-between text-sm text-gray-600 mb-2">
            <span>{status?.status || 'Processing...'}</span>
            <span>{progressPercentage}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className="bg-blue-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${progressPercentage}%` }}
            />
          </div>
        </div>
      )}

      {/* Expanded Details */}
      {expanded && (
        <div className="mt-4 pt-4 border-t border-gray-200 space-y-3">
          {/* Task ID */}
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-600">Task ID:</span>
            <code className="text-xs bg-white px-2 py-1 rounded border border-gray-200">
              {job.task_id}
            </code>
          </div>

          {/* Status */}
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-600">Status:</span>
            <span className="font-medium capitalize">{job.status}</span>
          </div>

          {/* Files */}
          {job.total_files > 0 && (
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">Files:</span>
              <span className="font-medium">
                {job.processed_files} / {job.total_files}
                {job.failed_files > 0 && (
                  <span className="text-red-600 ml-2">({job.failed_files} failed)</span>
                )}
              </span>
            </div>
          )}

          {/* Result */}
          {status?.result && (
            <div className="text-sm">
              <span className="text-gray-600">Result:</span>
              <pre className="mt-2 p-3 bg-white rounded border border-gray-200 text-xs overflow-auto">
                {JSON.stringify(status.result, null, 2)}
              </pre>
            </div>
          )}

          {/* Error */}
          {(job.error_message || status?.error) && (
            <div className="text-sm">
              <span className="text-red-600 font-medium">Error:</span>
              <p className="mt-1 p-3 bg-red-50 rounded border border-red-200 text-red-700 text-xs">
                {job.error_message || status?.error}
              </p>
            </div>
          )}

          {/* Timestamps */}
          {job.completed_at && (
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">Completed:</span>
              <span className="font-medium">{formatDate(job.completed_at)}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}, (prevProps, nextProps) => {
  // Re-render if key fields changed (especially status)
  return (
    prevProps.job.id === nextProps.job.id &&
    prevProps.job.status === nextProps.job.status &&
    prevProps.job.progress === nextProps.job.progress &&
    prevProps.job.processed_files === nextProps.job.processed_files
  );
});
