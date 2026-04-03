"""
Chat API endpoints.
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ollama_service import OllamaService
from app.services.cache_service import CacheService
from workers.vector_store_manager import VectorStoreManager
from workers.embedding_service import EmbeddingService

router = APIRouter()


class ChatRequest(BaseModel):
    """Chat request model."""
    query: str = Field(..., description="User query")
    conversation_id: Optional[str] = Field(None, description="Conversation ID")
    include_sources: bool = Field(True, description="Include source documents")


class Source(BaseModel):
    """Source document model."""
    title: str
    url: str
    excerpt: str
    relevance_score: float
    category: Optional[str] = None
    file_path: Optional[str] = None


class ChatResponse(BaseModel):
    """Chat response model."""
    response: str
    sources: list[Source]
    conversation_id: str
    confidence: float
    cached: bool = False


@router.post("/query", response_model=ChatResponse)
async def chat_query(request: ChatRequest):
    """
    Process chat query with RAG.
    
    Steps:
    1. Check cache for identical query
    2. Get conversation context if available
    3. Generate embedding for query
    4. Search vector database for relevant documents
    5. Build context from retrieved documents + conversation history
    6. Generate response using LLM
    7. Cache response
    8. Return response with sources
    """
    try:
        # Initialize services
        ollama = OllamaService()
        vector_store = VectorStoreManager()
        embedding_service = EmbeddingService()
        cache_service = CacheService()
        
        # Step 1: Get conversation context for continuity
        conversation_history = []
        if request.conversation_id:
            conversation_history = cache_service.get_conversation_context(request.conversation_id) or []
        
        # Step 2: Generate query embedding for vector search
        query_embedding = await embedding_service.embed_query_async(request.query)
        
        # Search vector database
        search_results = vector_store.search(
            query_embedding=query_embedding,
            limit=5
        )
        
        # Build context from results
        context_parts = []
        sources = []
        
        for idx, doc in enumerate(search_results):
            context_parts.append(f"[{idx + 1}] {doc['content']}")
            
            sources.append(Source(
                title=doc.get('title', 'Untitled'),
                url=doc.get('source_url', ''),
                excerpt=doc['content'][:200] + '...',
                relevance_score=doc.get('relevance_score', 0.0),
                category=doc.get('category'),
                file_path=doc.get('file_path')
            ))
        
        context = "\n\n".join(context_parts)
        
        # Build intelligent conversation context
        system_prompt = """You are a helpful QE (Quality Engineering) assistant. 
Answer questions based on the provided documentation context and maintain conversation continuity.

IMPORTANT: Format your response in Markdown with these guidelines:
- Use ## for section headings
- Use **bold** for emphasis on important terms
- Use `inline code` for commands, variables, or short code
- Use ```language code blocks``` for multi-line code examples
- Use - or * for bullet lists
- Use 1. 2. 3. for numbered lists
- Use > for important notes or quotes
- Cite sources using [1], [2], etc. when referencing information
- Use blank lines between paragraphs for readability
- If the context doesn't contain relevant information, say so clearly
- Maintain conversation continuity by understanding references to previous topics
- Don't repeat previous questions - focus on answering the current one

Always output valid Markdown format."""
        
        # Build messages with conversation history for context
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add recent conversation history (last 3 exchanges for context)
        if conversation_history:
            recent_history = conversation_history[-6:]  # Last 3 exchanges (6 messages)
            for msg in recent_history:
                messages.append({
                    "role": msg['role'],
                    "content": msg['content']
                })
        
        # Add current query with documentation context
        user_prompt = f"""Documentation context:
{context}

Question: {request.query}

Please provide a well-formatted answer based on the documentation context above."""
        
        messages.append({"role": "user", "content": user_prompt})
        
        response_text = await ollama.chat(messages=messages, temperature=0.7)
        
        # Calculate confidence based on relevance scores
        avg_relevance = sum(s.relevance_score for s in sources) / len(sources) if sources else 0.0
        
        # Prepare response
        response_data = {
            "response": response_text,
            "sources": [s.dict() for s in sources],
            "conversation_id": request.conversation_id or "new",
            "confidence": avg_relevance,
            "cached": False
        }
        
        # Update conversation history for continuity
        if request.conversation_id:
            conversation_history.append({"role": "user", "content": request.query})
            conversation_history.append({"role": "assistant", "content": response_text})
            # Keep only last 10 exchanges (20 messages) to avoid context overflow
            if len(conversation_history) > 20:
                conversation_history = conversation_history[-20:]
            cache_service.save_conversation_context(request.conversation_id, conversation_history)
        
        return ChatResponse(**response_data)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat query failed: {str(e)}")


@router.get("/conversations")
async def list_conversations():
    """List all conversations."""
    # TODO: Implement conversation persistence
    return {"conversations": []}


@router.get("/history/{conversation_id}")
async def get_conversation_history(conversation_id: str):
    """Get conversation history."""
    # TODO: Implement conversation history
    return {"messages": []}


@router.post("/feedback")
async def submit_feedback(
    message_id: str,
    rating: int,
    comment: Optional[str] = None
):
    """Submit feedback for a message."""
    # TODO: Implement feedback storage
    return {"status": "success"}


@router.get("/cache/stats")
async def get_cache_stats():
    """Get cache statistics."""
    cache_service = CacheService()
    return cache_service.get_stats()


@router.post("/cache/clear")
async def clear_cache():
    """Clear all cached responses."""
    cache_service = CacheService()
    deleted = cache_service.invalidate_cache()
    return {
        "status": "success",
        "deleted_keys": deleted,
        "message": f"Cleared {deleted} cached responses"
    }
