/**
 * Chat Interface Component
 * 
 * Main chat interface with message display and input
 */

import React, { useState, useRef, useEffect } from 'react';
import { Menu, Send, Loader2, MessageSquare } from 'lucide-react';
import { Conversation, Message } from '../../types';
import { apiService } from '../../services/api';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';

interface ChatInterfaceProps {
  conversation: Conversation;
  onUpdate: (conversation: Conversation) => void;
  onToggleSidebar: () => void;
  sidebarOpen: boolean;
}

export const ChatInterface: React.FC<ChatInterfaceProps> = ({
  conversation,
  onUpdate,
  onToggleSidebar,
  sidebarOpen,
}) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollToBottom();
  }, [conversation.messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSendMessage = async (content: string) => {
    if (!content.trim() || loading) return;

    // Add user message
    const userMessage: Message = {
      id: generateId(),
      role: 'user',
      content: content.trim(),
      timestamp: new Date(),
    };

    const updatedMessages = [...conversation.messages, userMessage];
    
    // Update conversation title if first message
    const updatedConversation = {
      ...conversation,
      title: conversation.messages.length === 0 ? content.substring(0, 50) : conversation.title,
      messages: updatedMessages,
      updated_at: new Date(),
    };
    
    onUpdate(updatedConversation);
    setLoading(true);
    setError(null);

    try {
      // Send to backend
      const response = await apiService.sendMessage({
        query: content,
        conversation_id: conversation.id,
        include_sources: true,
      });

      // Add assistant message
      const assistantMessage: Message = {
        id: generateId(),
        role: 'assistant',
        content: response.response,
        sources: response.sources,
        timestamp: new Date(),
      };

      const finalMessages = [...updatedMessages, assistantMessage];
      
      onUpdate({
        ...updatedConversation,
        messages: finalMessages,
        updated_at: new Date(),
      });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to get response. Please try again.');
      
      // Add error message
      const errorMessage: Message = {
        id: generateId(),
        role: 'assistant',
        content: '❌ Sorry, I encountered an error processing your request. Please try again.',
        timestamp: new Date(),
      };

      onUpdate({
        ...updatedConversation,
        messages: [...updatedMessages, errorMessage],
        updated_at: new Date(),
      });
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (messageId: string, rating: number) => {
    try {
      await apiService.submitFeedback(messageId, rating);
    } catch (err) {
      console.error('Failed to submit feedback:', err);
    }
  };

  return (
    <div className="h-full flex flex-col bg-white">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200 bg-white">
        <div className="flex items-center gap-3">
          {!sidebarOpen && (
            <button
              onClick={onToggleSidebar}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <Menu className="w-5 h-5" />
            </button>
          )}
          <div>
            <h2 className="text-lg font-semibold text-gray-900">{conversation.title}</h2>
            <p className="text-sm text-gray-500">
              {conversation.messages.length} message{conversation.messages.length !== 1 ? 's' : ''}
            </p>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-auto">
        {conversation.messages.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center max-w-md px-4">
              <MessageSquare className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-xl font-semibold text-gray-700 mb-2">
                Start a conversation
              </h3>
              <p className="text-gray-500 mb-6">
                Ask me anything about Quality Engineering, test automation, or testing best practices.
              </p>
              <div className="space-y-2 text-left">
                <div className="p-3 bg-gray-50 rounded-lg text-sm text-gray-700">
                  💡 "How do I handle dynamic elements in Selenium?"
                </div>
                <div className="p-3 bg-gray-50 rounded-lg text-sm text-gray-700">
                  💡 "What are best practices for test automation?"
                </div>
                <div className="p-3 bg-gray-50 rounded-lg text-sm text-gray-700">
                  💡 "How do I set up Katalon Studio?"
                </div>
              </div>
            </div>
          </div>
        ) : (
          <>
            <MessageList
              messages={conversation.messages}
              onFeedback={handleFeedback}
            />
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Error Display */}
      {error && (
        <div className="px-6 py-2 bg-red-50 border-t border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {/* Input */}
      <MessageInput
        onSend={handleSendMessage}
        disabled={loading}
        loading={loading}
      />
    </div>
  );
};

function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}
