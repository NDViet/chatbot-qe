/**
 * Repository Form Component
 * 
 * Form for adding new Git repositories
 */

import React, { useState } from 'react';
import { X, HelpCircle } from 'lucide-react';
import { RepositoryConfig } from '../../types';

interface RepositoryFormProps {
  onSubmit: (config: RepositoryConfig) => void;
  onCancel: () => void;
}

export const RepositoryForm: React.FC<RepositoryFormProps> = ({ onSubmit, onCancel }) => {
  const [config, setConfig] = useState<RepositoryConfig>({
    repo_url: '',
    github_token: '',
    target_paths: ['.'],
    branch: 'main',
    file_patterns: ['*.md', '*.rst', '*.txt'],
    incremental: true,
  });

  const [showAdvanced, setShowAdvanced] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate
    if (!config.repo_url) {
      alert('Repository URL is required');
      return;
    }

    // Clean up empty values
    const cleanConfig: RepositoryConfig = {
      ...config,
      github_token: config.github_token || undefined,
      target_paths: config.target_paths?.filter(p => p.trim()) || ['.'],
    };

    onSubmit(cleanConfig);
  };

  const handleTargetPathsChange = (value: string) => {
    const paths = value.split(',').map(p => p.trim()).filter(p => p);
    setConfig({ ...config, target_paths: paths.length > 0 ? paths : ['.'] });
  };

  const handleFilePatternsChange = (value: string) => {
    const patterns = value.split(',').map(p => p.trim()).filter(p => p);
    setConfig({ ...config, file_patterns: patterns });
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-auto">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <h2 className="text-xl font-bold text-gray-900">Add Git Repository</h2>
          <button
            onClick={onCancel}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-6 space-y-6">
          {/* Repository URL */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Repository URL *
            </label>
            <input
              type="text"
              value={config.repo_url}
              onChange={(e) => setConfig({ ...config, repo_url: e.target.value })}
              placeholder="https://github.com/username/repository"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
            <p className="mt-1 text-xs text-gray-500">
              GitHub repository URL (e.g., https://github.com/NDViet/test-automation-platform)
            </p>
          </div>

          {/* GitHub Token */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              GitHub Personal Access Token (PAT)
            </label>
            <input
              type="password"
              value={config.github_token}
              onChange={(e) => setConfig({ ...config, github_token: e.target.value })}
              placeholder="ghp_xxxxxxxxxxxxxxxxxxxx"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="mt-1 text-xs text-gray-500">
              Required for private repositories. Leave empty for public repos.
            </p>
          </div>

          {/* Target Paths */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Target Paths
            </label>
            <input
              type="text"
              value={config.target_paths?.join(', ') || '.'}
              onChange={(e) => handleTargetPathsChange(e.target.value)}
              placeholder="docs/, guides/, wiki/"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="mt-1 text-xs text-gray-500">
              Comma-separated folder paths to process. Use "." for entire repository.
            </p>
          </div>

          {/* Branch */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Branch
            </label>
            <input
              type="text"
              value={config.branch}
              onChange={(e) => setConfig({ ...config, branch: e.target.value })}
              placeholder="main"
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="mt-1 text-xs text-gray-500">
              Git branch to clone (default: main)
            </p>
          </div>

          {/* Advanced Options */}
          <div>
            <button
              type="button"
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="flex items-center gap-2 text-sm text-blue-600 hover:text-blue-700"
            >
              <HelpCircle className="w-4 h-4" />
              {showAdvanced ? 'Hide' : 'Show'} Advanced Options
            </button>

            {showAdvanced && (
              <div className="mt-4 space-y-4 p-4 bg-gray-50 rounded-lg">
                {/* File Patterns */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    File Patterns
                  </label>
                  <input
                    type="text"
                    value={config.file_patterns?.join(', ') || ''}
                    onChange={(e) => handleFilePatternsChange(e.target.value)}
                    placeholder="*.md, *.rst, *.txt"
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                  <p className="mt-1 text-xs text-gray-500">
                    File extensions to include (default: *.md, *.rst, *.txt)
                  </p>
                </div>

                {/* Incremental */}
                <div className="flex items-center">
                  <input
                    type="checkbox"
                    id="incremental"
                    checked={config.incremental}
                    onChange={(e) => setConfig({ ...config, incremental: e.target.checked })}
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                  />
                  <label htmlFor="incremental" className="ml-2 text-sm text-gray-700">
                    Incremental update (only process changed files)
                  </label>
                </div>
              </div>
            )}
          </div>

          {/* Actions */}
          <div className="flex gap-3 pt-4 border-t border-gray-200">
            <button
              type="button"
              onClick={onCancel}
              className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              Start Ingestion
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
