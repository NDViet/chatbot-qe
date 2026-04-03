/**
 * Chat Panel Component
 * 
 * Main chat interface with conversation management
 */

import React, { useState, useEffect } from 'react';
import { MessageSquare, Plus } from 'lucide-react';
import { Conversation, Message } from '../../types';
import { ConversationList } from './ConversationList';
import { ChatInterface } from './ChatInterface';

export const ChatPanel: React.FC = () => {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  useEffect(() => {
    loadConversations();
  }, []);

  const loadConversations = () => {
    // Load from localStorage for now
    const stored = localStorage.getItem('conversations');
    if (stored) {
      const parsed = JSON.parse(stored);
      const conversations = parsed.map((c: any) => ({
        ...c,
        created_at: new Date(c.created_at),
        updated_at: new Date(c.updated_at),
        messages: c.messages.map((m: any) => ({
          ...m,
          timestamp: new Date(m.timestamp),
        })),
      }));
      setConversations(conversations);
      
      // Set first conversation as active if none selected
      if (!activeConversationId && conversations.length > 0) {
        setActiveConversationId(conversations[0].id);
      }
    }
  };

  const saveConversations = (convs: Conversation[]) => {
    localStorage.setItem('conversations', JSON.stringify(convs));
    setConversations(convs);
  };

  const handleNewConversation = () => {
    const newConversation: Conversation = {
      id: generateId(),
      title: 'New Conversation',
      messages: [],
      created_at: new Date(),
      updated_at: new Date(),
    };

    const updated = [newConversation, ...conversations];
    saveConversations(updated);
    setActiveConversationId(newConversation.id);
  };

  const handleSelectConversation = (id: string) => {
    setActiveConversationId(id);
  };

  const handleUpdateConversation = (updatedConversation: Conversation) => {
    const updated = conversations.map((c) =>
      c.id === updatedConversation.id ? updatedConversation : c
    );
    saveConversations(updated);
  };

  const handleDeleteConversation = (id: string) => {
    if (!window.confirm('Delete this conversation?')) return;
    
    const updated = conversations.filter((c) => c.id !== id);
    saveConversations(updated);
    
    if (activeConversationId === id) {
      setActiveConversationId(updated.length > 0 ? updated[0].id : null);
    }
  };

  const activeConversation = conversations.find((c) => c.id === activeConversationId);

  return (
    <div className="h-full flex bg-gray-50">
      {/* Sidebar - Conversation List */}
      {sidebarOpen && (
        <div className="w-80 bg-white border-r border-gray-200 flex flex-col">
          <div className="p-4 border-b border-gray-200">
            <button
              onClick={handleNewConversation}
              className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              <Plus className="w-5 h-5" />
              New Conversation
            </button>
          </div>

          <ConversationList
            conversations={conversations}
            activeId={activeConversationId}
            onSelect={handleSelectConversation}
            onDelete={handleDeleteConversation}
          />
        </div>
      )}

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {activeConversation ? (
          <ChatInterface
            conversation={activeConversation}
            onUpdate={handleUpdateConversation}
            onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
            sidebarOpen={sidebarOpen}
          />
        ) : (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <MessageSquare className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h2 className="text-xl font-semibold text-gray-700 mb-2">
                No conversation selected
              </h2>
              <p className="text-gray-500 mb-4">
                Start a new conversation to begin chatting
              </p>
              <button
                onClick={handleNewConversation}
                className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                Start Chatting
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}
