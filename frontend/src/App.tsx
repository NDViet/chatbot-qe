/**
 * Main Application Component
 */

import React, { useState } from 'react';
import { Settings, MessageSquare } from 'lucide-react';
import { ChatPanel } from './components/Chat/ChatPanel';
import { ConfigurationPanel } from './components/Configuration/ConfigurationPanel';
import './App.css';

function App() {
  const [activeView, setActiveView] = useState<'chat' | 'config'>('chat');

  return (
    <div className="h-screen flex flex-col bg-gray-50">
      {/* Top Navigation */}
      <nav className="bg-white border-b border-gray-200 px-6 py-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <MessageSquare className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">QE Assistant</h1>
              <p className="text-xs text-gray-500">AI-Powered Quality Engineering Chatbot</p>
            </div>
          </div>

          {/* View Switcher */}
          <div className="flex gap-2 bg-gray-100 p-1 rounded-lg">
            <button
              onClick={() => setActiveView('chat')}
              className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors ${
                activeView === 'chat'
                  ? 'bg-white text-blue-600 shadow-sm'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <MessageSquare className="w-4 h-4" />
              <span className="font-medium">Chat</span>
            </button>
            <button
              onClick={() => setActiveView('config')}
              className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors ${
                activeView === 'config'
                  ? 'bg-white text-blue-600 shadow-sm'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <Settings className="w-4 h-4" />
              <span className="font-medium">Configuration</span>
            </button>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="flex-1 overflow-hidden">
        {activeView === 'chat' ? <ChatPanel /> : <ConfigurationPanel />}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 px-6 py-2 text-center text-xs text-gray-500">
        Powered by Ollama (Local LLM) • No cloud dependencies
      </footer>
    </div>
  );
}

export default App;
