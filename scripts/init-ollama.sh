#!/bin/bash
# Initialize Ollama with required models

set -e

echo "Waiting for Ollama to be ready..."
sleep 10

# Pull required models
echo "Pulling Llama 3.2 3B model (CPU-optimized)..."
curl -X POST http://ollama:11434/api/pull -d '{"name": "llama3.2:3b"}'

echo ""
echo "Pulling nomic-embed-text embedding model..."
curl -X POST http://ollama:11434/api/pull -d '{"name": "nomic-embed-text"}'

echo ""
echo "Ollama models ready!"
echo "Available models:"
curl http://ollama:11434/api/tags

echo ""
echo "✓ Ollama initialization complete"
