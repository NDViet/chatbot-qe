"""
API endpoints for Git repository ingestion.
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.repository import Repository, IngestionJob
from workers.git_ingestion_worker import ingest_git_repository
from workers.celery_app import celery_app

router = APIRouter()


class GitIngestionRequest(BaseModel):
    """Request model for Git repository ingestion."""
    
    repo_url: str = Field(..., description="GitHub repository URL", example="https://github.com/NDViet/test-automation-platform")
    github_token: Optional[str] = Field(None, description="GitHub Personal Access Token (PAT) for private repos")
    target_paths: Optional[List[str]] = Field(default=['.'], description="Folder paths to process", example=["docs/", "guides/"])
    branch: str = Field(default="main", description="Branch to clone")
    file_patterns: Optional[List[str]] = Field(default=['*.md', '*.rst', '*.txt'], description="File patterns to include")
    exclude_patterns: Optional[List[str]] = Field(default=None, description="Patterns to exclude")
    incremental: bool = Field(default=True, description="Only process changed files")


class IngestionResponse(BaseModel):
    """Response model for ingestion request."""
    
    task_id: str
    status: str
    message: str
    repo_url: str


class IngestionStatusResponse(BaseModel):
    """Response model for ingestion status."""
    
    task_id: str
    status: str
    progress: Optional[int] = None
    total: Optional[int] = None
    result: Optional[dict] = None
    error: Optional[str] = None


@router.post("/ingest-repo", response_model=IngestionResponse)
async def trigger_git_ingestion(
    request: GitIngestionRequest,
    db: Session = Depends(get_db)
):
    """
    Trigger Git repository ingestion.
    
    This endpoint queues a Celery task to:
    1. Clone the specified GitHub repository
    2. Extract files from target paths
    3. Parse and chunk documents
    4. Generate embeddings
    5. Index in vector database
    
    **Parameters:**
    - **repo_url**: GitHub repository URL (required)
    - **github_token**: GitHub PAT for private repos (optional)
    - **target_paths**: Specific folders to process, default is ['.'] for entire repo
    - **branch**: Git branch to clone, default is 'main'
    - **file_patterns**: File extensions to include, default is ['*.md', '*.rst', '*.txt']
    - **exclude_patterns**: Patterns to exclude (e.g., node_modules)
    - **incremental**: Only process changed files since last ingestion
    
    **Example:**
    ```json
    {
        "repo_url": "https://github.com/NDViet/test-automation-platform",
        "github_token": "ghp_xxxxxxxxxxxx",
        "target_paths": ["docs/", "guides/"],
        "branch": "main"
    }
    ```
    
    **Returns:**
    - task_id: Celery task ID for tracking progress
    - status: Initial status (queued)
    - message: Success message
    """
    try:
        # Queue Celery task
        task = ingest_git_repository.delay(
            repo_url=request.repo_url,
            github_token=request.github_token,
            target_paths=request.target_paths,
            branch=request.branch,
            file_patterns=request.file_patterns,
            exclude_patterns=request.exclude_patterns,
            incremental=request.incremental
        )
        
        # Create ingestion job record
        job = IngestionJob(
            task_id=task.id,
            repo_url=request.repo_url,
            branch=request.branch,
            target_paths=request.target_paths,
            status="queued"
        )
        db.add(job)
        db.commit()
        
        return IngestionResponse(
            task_id=task.id,
            status="queued",
            message=f"Repository ingestion queued successfully",
            repo_url=request.repo_url
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to queue ingestion: {str(e)}")


@router.get("/ingestion-status/{task_id}", response_model=IngestionStatusResponse)
async def get_ingestion_status(
    task_id: str,
    db: Session = Depends(get_db)
):
    """
    Get status of an ingestion task.
    
    **Parameters:**
    - **task_id**: Celery task ID returned from /ingest-repo
    
    **Returns:**
    - task_id: Task identifier
    - status: Current status (queued, running, completed, failed)
    - progress: Current progress (0-100)
    - result: Final result if completed
    - error: Error message if failed
    """
    try:
        # Get task result from Celery
        task = celery_app.AsyncResult(task_id)
        
        # Get job from database
        job = db.query(IngestionJob).filter(IngestionJob.task_id == task_id).first()
        
        response = IngestionStatusResponse(
            task_id=task_id,
            status=task.state.lower()
        )
        
        if task.state == 'PENDING':
            response.status = 'queued'
            response.progress = 0
            
        elif task.state == 'PROGRESS':
            info = task.info or {}
            response.status = 'running'
            response.progress = info.get('current', 0)
            response.total = info.get('total', 100)
            
        elif task.state == 'SUCCESS':
            response.status = 'completed'
            response.progress = 100
            response.result = task.result
            
        elif task.state == 'FAILURE':
            response.status = 'failed'
            response.error = str(task.info)
            
        # Update from database if available
        if job:
            response.status = job.status
            if job.result:
                response.result = job.result
            if job.error_message:
                response.error = job.error_message
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")


@router.get("/repositories")
async def list_repositories(
    db: Session = Depends(get_db),
    active_only: bool = True
):
    """
    List all registered repositories.
    
    **Parameters:**
    - **active_only**: Only return active repositories (default: true)
    
    **Returns:**
    List of repositories with metadata
    """
    try:
        query = db.query(Repository)
        
        if active_only:
            query = query.filter(Repository.is_active == True)
        
        repos = query.all()
        
        return {
            "repositories": [
                {
                    "id": str(repo.id),
                    "repo_url": repo.repo_url,
                    "repo_hash": repo.repo_hash,
                    "branch": repo.branch,
                    "target_paths": repo.target_paths,
                    "last_commit_sha": repo.last_commit_sha,
                    "last_indexed_at": repo.last_indexed_at.isoformat() if repo.last_indexed_at else None,
                    "files_count": repo.files_count,
                    "is_active": repo.is_active
                }
                for repo in repos
            ],
            "total": len(repos)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list repositories: {str(e)}")


@router.get("/ingestion-jobs")
async def list_ingestion_jobs(
    db: Session = Depends(get_db),
    limit: int = 50,
    status: Optional[str] = None
):
    """
    List recent ingestion jobs.
    
    **Parameters:**
    - **limit**: Maximum number of jobs to return (default: 50)
    - **status**: Filter by status (queued, running, completed, failed)
    
    **Returns:**
    List of ingestion jobs
    """
    try:
        query = db.query(IngestionJob)
        
        if status:
            query = query.filter(IngestionJob.status == status)
        
        jobs = query.order_by(IngestionJob.created_at.desc()).limit(limit).all()
        
        return {
            "jobs": [
                {
                    "id": str(job.id),
                    "task_id": job.task_id,
                    "repo_url": job.repo_url,
                    "branch": job.branch,
                    "status": job.status,
                    "progress": job.progress,
                    "total_files": job.total_files,
                    "processed_files": job.processed_files,
                    "failed_files": job.failed_files,
                    "created_at": job.created_at.isoformat(),
                    "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                    "error_message": job.error_message
                }
                for job in jobs
            ],
            "total": len(jobs)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list jobs: {str(e)}")


@router.delete("/repository/{repo_hash}")
async def delete_repository(
    repo_hash: str,
    db: Session = Depends(get_db)
):
    """
    Delete a repository and all its indexed documents.
    
    **Parameters:**
    - **repo_hash**: Repository hash identifier
    
    **Returns:**
    Deletion status
    """
    try:
        # Find repository
        repo = db.query(Repository).filter(Repository.repo_hash == repo_hash).first()
        
        if not repo:
            raise HTTPException(status_code=404, detail="Repository not found")
        
        # Delete from vector store
        from workers.vector_store_manager import VectorStoreManager
        vector_store = VectorStoreManager()
        deleted_count = vector_store.delete_by_repo(repo_hash)
        
        # Delete from database
        db.delete(repo)
        db.commit()
        
        return {
            "status": "success",
            "message": f"Deleted repository and {deleted_count} indexed documents",
            "repo_url": repo.repo_url,
            "documents_deleted": deleted_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete repository: {str(e)}")
