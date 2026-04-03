"""
Git Repository Ingestion Worker

Clones Git repositories and processes documents for RAG indexing.

Input Parameters:
- github_token: GitHub Personal Access Token (PAT) for authentication
- repo_url: GitHub repository URL to clone
- target_paths: List of folder paths to process (default: ['.'] for root)
"""

import os
import shutil
import tempfile
import hashlib
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path
from datetime import datetime

from celery import Task
from git import Repo, GitCommandError
from pathspec import PathSpec
from pathspec.patterns import GitWildMatchPattern

from workers.celery_app import celery_app
from workers.document_processor import DocumentProcessor
from workers.embedding_service import EmbeddingService
from workers.vector_store_manager import VectorStoreManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GitIngestionTask(Task):
    """Base task with error handling and status updates."""
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure."""
        logger.error(f"Task {task_id} failed: {exc}")
        logger.error(f"Traceback: {einfo}")
        # Update database with failure status
        try:
            from app.db.session import get_db
            from app.models.ingestion import IngestionJob
            
            db = next(get_db())
            job = db.query(IngestionJob).filter(IngestionJob.task_id == task_id).first()
            if job:
                job.status = 'failed'
                job.error_message = str(exc)
                job.completed_at = datetime.utcnow()
                db.commit()
        except Exception as e:
            logger.error(f"Failed to update job status: {e}")
    
    def on_success(self, retval, task_id, args, kwargs):
        """Handle task success."""
        logger.info(f"Task {task_id} completed successfully")
        try:
            from app.db.session import get_db
            from app.models.ingestion import IngestionJob
            
            db = next(get_db())
            job = db.query(IngestionJob).filter(IngestionJob.task_id == task_id).first()
            if job:
                job.status = 'completed'
                job.result = retval
                job.completed_at = datetime.utcnow()
                db.commit()
        except Exception as e:
            logger.error(f"Failed to update job status: {e}")


@celery_app.task(
    base=GitIngestionTask,
    bind=True,
    name='workers.ingest_git_repo',
    max_retries=3,
    default_retry_delay=300  # 5 minutes
)
def ingest_git_repository(
    self,
    repo_url: str,
    github_token: Optional[str] = None,
    target_paths: Optional[List[str]] = None,
    branch: str = "main",
    file_patterns: Optional[List[str]] = None,
    exclude_patterns: Optional[List[str]] = None,
    incremental: bool = True
) -> Dict[str, Any]:
    """
    Clone a Git repository and extract documents for indexing.
    
    Args:
        repo_url: GitHub repository URL (e.g., https://github.com/user/repo)
        github_token: GitHub Personal Access Token (PAT) for private repos
        target_paths: Specific folder paths to process (e.g., ['docs/', 'wiki/'])
                     Default: ['.'] processes entire repository
        branch: Branch to clone (default: 'main')
        file_patterns: File patterns to include (e.g., ['*.md', '*.rst'])
                      Default: ['*.md', '*.rst', '*.txt']
        exclude_patterns: Patterns to exclude (e.g., ['**/node_modules/**'])
        incremental: Only process changed files since last ingestion
    
    Returns:
        Dict with ingestion statistics and status
    
    Example:
        result = ingest_git_repository.delay(
            repo_url='https://github.com/NDViet/test-automation-platform',
            github_token='ghp_xxxxxxxxxxxx',
            target_paths=['docs/', 'guides/'],
            branch='main'
        )
    """
    logger.info(f"Starting Git ingestion for: {repo_url}")
    logger.info(f"Target paths: {target_paths or ['.']} | Branch: {branch}")
    
    # Update task state
    self.update_state(
        state='PROGRESS',
        meta={
            'status': 'Initializing',
            'current': 0,
            'total': 100,
            'repo_url': repo_url
        }
    )
    
    # Set defaults
    if target_paths is None:
        target_paths = ['.']  # Process entire repo by default
    
    if file_patterns is None:
        file_patterns = ['*.md', '*.rst', '*.txt', '*.pdf', '*.html']
    
    if exclude_patterns is None:
        exclude_patterns = [
            '**/node_modules/**',
            '**/.git/**',
            '**/venv/**',
            '**/env/**',
            '**/__pycache__/**',
            '**/dist/**',
            '**/build/**',
            '**/.next/**',
            '**/target/**',
        ]
    
    # Create temporary directory for cloning
    temp_dir = tempfile.mkdtemp(prefix='git_ingest_')
    logger.info(f"Created temporary directory: {temp_dir}")
    
    try:
        # Step 1: Clone repository
        self.update_state(
            state='PROGRESS',
            meta={
                'status': 'Cloning repository',
                'current': 10,
                'total': 100,
                'repo_url': repo_url
            }
        )
        
        repo = clone_repository(
            repo_url=repo_url,
            target_dir=temp_dir,
            branch=branch,
            github_token=github_token
        )
        
        logger.info(f"Successfully cloned repository to {temp_dir}")
        
        # Step 2: Get repository metadata
        repo_hash = get_repo_hash(repo_url)
        last_commit = repo.head.commit.hexsha
        commit_date = datetime.fromtimestamp(repo.head.commit.committed_date)
        
        logger.info(f"Repository hash: {repo_hash}")
        logger.info(f"Latest commit: {last_commit}")
        logger.info(f"Commit date: {commit_date}")
        
        # Step 3: Check if incremental update is possible
        if incremental:
            previous_commit = get_last_indexed_commit(repo_hash)
            if previous_commit == last_commit:
                logger.info(f"Repository {repo_url} is up to date (commit: {last_commit})")
                return {
                    "status": "up_to_date",
                    "repo_url": repo_url,
                    "commit": last_commit,
                    "files_processed": 0,
                    "message": "No changes since last ingestion"
                }
            
            if previous_commit:
                logger.info(f"Incremental update from {previous_commit} to {last_commit}")
        
        # Step 4: Extract files from target paths
        self.update_state(
            state='PROGRESS',
            meta={
                'status': 'Extracting files',
                'current': 30,
                'total': 100,
                'repo_url': repo_url
            }
        )
        
        files_to_process = extract_files(
            repo_dir=temp_dir,
            target_paths=target_paths,
            file_patterns=file_patterns,
            exclude_patterns=exclude_patterns
        )
        
        logger.info(f"Found {len(files_to_process)} files to process")
        
        if not files_to_process:
            logger.warning(f"No files found matching patterns in {target_paths}")
            return {
                "status": "no_files",
                "repo_url": repo_url,
                "commit": last_commit,
                "files_processed": 0,
                "message": f"No files found in {target_paths} matching {file_patterns}"
            }
        
        # Step 5: Queue document processing tasks with cleanup callback
        self.update_state(
            state='PROGRESS',
            meta={
                'status': f'Processing {len(files_to_process)} files',
                'current': 50,
                'total': 100,
                'repo_url': repo_url,
                'files_found': len(files_to_process)
            }
        )
        
        processed_count = 0
        failed_count = 0
        task_ids = []
        
        for idx, file_path in enumerate(files_to_process):
            try:
                # Get relative path from repo root
                relative_path = str(file_path.relative_to(temp_dir))
                
                # Queue document processing task
                # Add cleanup callback for the last file
                is_last_file = (idx == len(files_to_process) - 1)
                
                task = process_document_task.apply_async(
                    args=(
                        str(file_path),
                        repo_url,
                        repo_hash,
                        last_commit,
                        relative_path,
                        github_token,
                        temp_dir if is_last_file else None  # Pass temp_dir only for last file
                    ),
                    link=cleanup_temp_directory.s(temp_dir) if is_last_file else None
                )
                
                task_ids.append(task.id)
                processed_count += 1
                
                # Update progress
                if (idx + 1) % 10 == 0:
                    progress = 50 + int((idx + 1) / len(files_to_process) * 40)
                    self.update_state(
                        state='PROGRESS',
                        meta={
                            'status': f'Queued {idx + 1}/{len(files_to_process)} files',
                            'current': progress,
                            'total': 100,
                            'repo_url': repo_url
                        }
                    )
                
            except Exception as e:
                logger.error(f"Failed to queue file {file_path}: {e}")
                failed_count += 1
        
        # Step 6: Update repository metadata in database
        save_repo_metadata(
            repo_hash=repo_hash,
            repo_url=repo_url,
            last_commit=last_commit,
            commit_date=commit_date,
            branch=branch,
            target_paths=target_paths,
            files_count=processed_count,
            last_indexed=datetime.utcnow()
        )
        
        logger.info(f"Ingestion completed: {processed_count} files queued, {failed_count} failed")
        
        return {
            "status": "success",
            "repo_url": repo_url,
            "repo_hash": repo_hash,
            "commit": last_commit,
            "commit_date": commit_date.isoformat(),
            "branch": branch,
            "target_paths": target_paths,
            "files_processed": processed_count,
            "files_failed": failed_count,
            "total_files": len(files_to_process),
            "task_ids": task_ids[:10],  # Return first 10 task IDs
            "message": f"Successfully queued {processed_count} files for processing"
        }
        
    except GitCommandError as e:
        error_msg = str(e)
        logger.error(f"Git error while cloning {repo_url}: {e}")
        
        # Don't retry if it's an authentication error - it will fail again
        if 'Authentication failed' in error_msg or 'could not read Username' in error_msg:
            logger.error("Authentication error - not retrying. Please check GitHub token.")
            raise Exception(f"Authentication failed for {repo_url}. Please provide a valid GitHub token.")
        
        # Retry with all original arguments preserved for other errors
        raise self.retry(
            exc=e,
            countdown=300,  # Retry after 5 minutes
            kwargs={
                'repo_url': repo_url,
                'github_token': github_token,
                'target_paths': target_paths,
                'branch': branch,
                'file_patterns': file_patterns,
                'exclude_patterns': exclude_patterns,
                'incremental': incremental
            }
        )
        
    except Exception as e:
        logger.error(f"Ingestion failed for {repo_url}: {e}")
        raise
        
    finally:
        # Don't cleanup immediately - let worker tasks read files first
        # Cleanup will happen via periodic cleanup task or OS temp cleanup
        logger.info(f"Temporary directory preserved for worker tasks: {temp_dir}")
        logger.info(f"Files will be cleaned up by periodic cleanup task")


def clone_repository(
    repo_url: str,
    target_dir: str,
    branch: str,
    github_token: Optional[str] = None
) -> Repo:
    """
    Clone Git repository with authentication support.
    
    Args:
        repo_url: Repository URL
        target_dir: Directory to clone into
        branch: Branch to clone
        github_token: GitHub PAT for authentication
    
    Returns:
        GitPython Repo object
    """
    # Add authentication token to URL if provided
    clone_url = repo_url
    if github_token and repo_url.startswith('https://github.com'):
        # Format: https://TOKEN@github.com/user/repo.git
        clone_url = repo_url.replace('https://github.com', f'https://{github_token}@github.com')
        logger.info("Using authenticated clone with GitHub token")
    
    try:
        logger.info(f"Cloning {repo_url} (branch: {branch})...")
        
        repo = Repo.clone_from(
            url=clone_url,
            to_path=target_dir,
            branch=branch,
            depth=1,  # Shallow clone for efficiency
            single_branch=True,
            no_checkout=False
        )
        
        logger.info(f"Successfully cloned repository")
        logger.info(f"Latest commit: {repo.head.commit.hexsha}")
        logger.info(f"Commit message: {repo.head.commit.message.strip()}")
        
        return repo
        
    except GitCommandError as e:
        if 'Authentication failed' in str(e) or 'could not read Username' in str(e):
            logger.error("Authentication failed. Please provide a valid GitHub token for private repositories.")
        elif 'Repository not found' in str(e):
            logger.error(f"Repository not found: {repo_url}")
        elif f"Remote branch {branch} not found" in str(e):
            logger.error(f"Branch '{branch}' not found in repository")
        else:
            logger.error(f"Failed to clone repository: {e}")
        raise


def extract_files(
    repo_dir: str,
    target_paths: List[str],
    file_patterns: List[str],
    exclude_patterns: List[str]
) -> List[Path]:
    """
    Extract files matching patterns from target paths.
    
    Args:
        repo_dir: Repository root directory
        target_paths: Paths to search within
        file_patterns: File patterns to include
        exclude_patterns: Patterns to exclude
    
    Returns:
        List of Path objects for files to process
    """
    repo_path = Path(repo_dir)
    files_to_process = []
    
    # Create exclude spec
    exclude_spec = PathSpec.from_lines(GitWildMatchPattern, exclude_patterns)
    
    logger.info(f"Searching for files in: {target_paths}")
    logger.info(f"File patterns: {file_patterns}")
    logger.info(f"Exclude patterns: {exclude_patterns}")
    
    for target_path in target_paths:
        search_path = repo_path / target_path
        
        if not search_path.exists():
            logger.warning(f"Target path does not exist: {target_path}")
            continue
        
        logger.info(f"Scanning: {search_path}")
        
        # Find all matching files
        for pattern in file_patterns:
            for file_path in search_path.rglob(pattern):
                if file_path.is_file():
                    # Check if file should be excluded
                    relative_path = file_path.relative_to(repo_path)
                    
                    if not exclude_spec.match_file(str(relative_path)):
                        files_to_process.append(file_path)
                        logger.debug(f"Found: {relative_path}")
                    else:
                        logger.debug(f"Excluded: {relative_path}")
    
    # Remove duplicates
    files_to_process = list(set(files_to_process))
    
    # Sort by path for consistent processing
    files_to_process.sort()
    
    logger.info(f"Total files to process: {len(files_to_process)}")
    
    return files_to_process


def get_repo_hash(repo_url: str) -> str:
    """Generate unique hash for repository URL."""
    return hashlib.sha256(repo_url.encode()).hexdigest()[:16]


def get_last_indexed_commit(repo_hash: str) -> Optional[str]:
    """Get last indexed commit SHA from database."""
    try:
        from app.db.session import get_db
        from app.models.repository import Repository
        
        db = next(get_db())
        repo = db.query(Repository).filter(Repository.repo_hash == repo_hash).first()
        
        if repo:
            return repo.last_commit_sha
        return None
        
    except Exception as e:
        logger.error(f"Failed to get last indexed commit: {e}")
        return None


def save_repo_metadata(
    repo_hash: str,
    repo_url: str,
    last_commit: str,
    commit_date: datetime,
    branch: str,
    target_paths: List[str],
    files_count: int,
    last_indexed: datetime
):
    """Save repository metadata to database."""
    try:
        from app.db.session import get_db
        from app.models.repository import Repository
        
        db = next(get_db())
        
        # Check if repository exists
        repo = db.query(Repository).filter(Repository.repo_hash == repo_hash).first()
        
        if repo:
            # Update existing
            repo.last_commit_sha = last_commit
            repo.last_commit_date = commit_date
            repo.branch = branch
            repo.target_paths = target_paths
            repo.files_count = files_count
            repo.last_indexed_at = last_indexed
            logger.info(f"Updated repository metadata for {repo_url}")
        else:
            # Create new
            repo = Repository(
                repo_hash=repo_hash,
                repo_url=repo_url,
                last_commit_sha=last_commit,
                last_commit_date=commit_date,
                branch=branch,
                target_paths=target_paths,
                files_count=files_count,
                last_indexed_at=last_indexed,
                created_at=datetime.utcnow()
            )
            db.add(repo)
            logger.info(f"Created repository metadata for {repo_url}")
        
        db.commit()
        
    except Exception as e:
        logger.error(f"Failed to save repository metadata: {e}")


@celery_app.task(name='workers.process_document', bind=True)
def process_document_task(
    self,
    file_path: str,
    repo_url: str,
    repo_hash: str,
    commit_sha: str,
    relative_path: str,
    github_token: Optional[str] = None,
    temp_dir_to_cleanup: Optional[str] = None
) -> Dict[str, Any]:
    """
    Process a single document: parse, extract metadata, and queue for embedding.
    
    Args:
        file_path: Absolute path to file
        repo_url: Repository URL
        repo_hash: Repository hash
        commit_sha: Commit SHA
        relative_path: Relative path from repo root
        github_token: GitHub token (for constructing source URLs)
    
    Returns:
        Dict with processing status
    """
    logger.info(f"Processing document: {relative_path}")
    
    try:
        # Read file content
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        if not content.strip():
            logger.warning(f"Empty file: {relative_path}")
            return {
                "status": "skipped",
                "file": relative_path,
                "reason": "empty_file"
            }
        
        # Get file extension
        file_ext = Path(file_path).suffix.lower()
        
        # Parse document based on file type
        processor = DocumentProcessor()
        parsed_content = processor.parse_document(content, file_ext)
        
        if not parsed_content.strip():
            logger.warning(f"No content after parsing: {relative_path}")
            return {
                "status": "skipped",
                "file": relative_path,
                "reason": "no_content_after_parsing"
            }
        
        # Extract metadata
        metadata = {
            "source": repo_url,
            "source_type": "github",
            "file_path": relative_path,
            "file_type": file_ext,
            "commit_sha": commit_sha,
            "repo_hash": repo_hash,
            "title": processor.extract_title(parsed_content, relative_path),
            "category": processor.infer_category(relative_path),
            "last_updated": datetime.utcnow().isoformat(),
            "file_size": len(content),
            "source_url": construct_github_url(repo_url, relative_path, commit_sha)
        }
        
        logger.info(f"Parsed {relative_path}: {len(parsed_content)} chars, category: {metadata['category']}")
        
        # Queue embedding task
        task = embed_and_index_task.delay(
            content=parsed_content,
            metadata=metadata
        )
        
        return {
            "status": "success",
            "file": relative_path,
            "size": len(content),
            "parsed_size": len(parsed_content),
            "category": metadata['category'],
            "embedding_task_id": task.id
        }
        
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        return {
            "status": "failed",
            "file": relative_path,
            "error": "file_not_found"
        }
        
    except Exception as e:
        logger.error(f"Failed to process document {relative_path}: {e}")
        return {
            "status": "failed",
            "file": relative_path,
            "error": str(e)
        }


@celery_app.task(name='workers.embed_and_index', bind=True)
def embed_and_index_task(
    self,
    content: str,
    metadata: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Chunk, embed, and index document content.
    
    Args:
        content: Document content
        metadata: Document metadata
    
    Returns:
        Dict with indexing status
    """
    logger.info(f"Embedding and indexing: {metadata.get('file_path', 'unknown')}")
    
    try:
        # Initialize services
        processor = DocumentProcessor()
        embedding_service = EmbeddingService()
        vector_store = VectorStoreManager()
        
        # Step 1: Chunk document
        chunks = processor.chunk_document(content, metadata)
        logger.info(f"Created {len(chunks)} chunks")
        
        if not chunks:
            logger.warning("No chunks created")
            return {
                "status": "skipped",
                "reason": "no_chunks",
                "file": metadata.get('file_path')
            }
        
        # Step 2: Generate embeddings (batched for efficiency)
        chunk_texts = [chunk['content'] for chunk in chunks]
        embeddings = embedding_service.embed_documents(chunk_texts)
        logger.info(f"Generated {len(embeddings)} embeddings")
        
        # Step 3: Index in vector store
        indexed_count = 0
        
        for chunk, embedding in zip(chunks, embeddings):
            try:
                vector_store.add_document(
                    content=chunk['content'],
                    embedding=embedding,
                    metadata={**metadata, **chunk['metadata']}
                )
                indexed_count += 1
            except Exception as e:
                logger.error(f"Failed to index chunk: {e}")
        
        logger.info(f"Indexed {indexed_count}/{len(chunks)} chunks for {metadata.get('file_path')}")
        
        return {
            "status": "success",
            "file": metadata.get('file_path'),
            "chunks_created": len(chunks),
            "chunks_indexed": indexed_count,
            "embeddings_generated": len(embeddings)
        }
        
    except Exception as e:
        logger.error(f"Failed to embed and index: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)


def construct_github_url(repo_url: str, file_path: str, commit_sha: str) -> str:
    """Construct GitHub URL for file."""
    # Remove .git suffix if present
    repo_url = repo_url.rstrip('.git')
    
    # Construct blob URL
    return f"{repo_url}/blob/{commit_sha}/{file_path}"


@celery_app.task(name='workers.sync_all_repositories')
def sync_all_repositories():
    """Periodic task to sync all registered repositories."""
    logger.info("Starting periodic repository sync")
    
    try:
        from app.db.session import get_db
        from app.models.repository import Repository
        
        db = next(get_db())
        repos = db.query(Repository).filter(Repository.is_active == True).all()
        
        logger.info(f"Found {len(repos)} active repositories to sync")
        
        synced_count = 0
        for repo in repos:
            try:
                task = ingest_git_repository.delay(
                    repo_url=repo.repo_url,
                    github_token=repo.github_token,  # Stored encrypted in DB
                    target_paths=repo.target_paths,
                    branch=repo.branch,
                    incremental=True
                )
                logger.info(f"Queued sync for {repo.repo_url}: {task.id}")
                synced_count += 1
            except Exception as e:
                logger.error(f"Failed to queue sync for {repo.repo_url}: {e}")
        
        return {
            "status": "success",
            "repositories_synced": synced_count,
            "total_repositories": len(repos)
        }
        
    except Exception as e:
        logger.error(f"Failed to sync repositories: {e}")
        return {
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(name='workers.cleanup_temp_directory')
def cleanup_temp_directory(result: Dict[str, Any], temp_dir: str) -> Dict[str, Any]:
    """
    Cleanup temporary directory after all files are processed.
    This is called as a callback after the last process_document_task completes.
    
    Args:
        result: Result from previous task
        temp_dir: Temporary directory to cleanup
    
    Returns:
        Cleanup status
    """
    logger.info(f"Cleaning up temporary directory: {temp_dir}")
    
    try:
        if os.path.exists(temp_dir):
            # Calculate size before deletion
            dir_size = sum(
                os.path.getsize(os.path.join(dirpath, filename))
                for dirpath, dirnames, filenames in os.walk(temp_dir)
                for filename in filenames
            )
            
            shutil.rmtree(temp_dir, ignore_errors=True)
            logger.info(f"Successfully cleaned up {temp_dir} ({dir_size / 1024 / 1024:.2f} MB)")
            
            return {
                "status": "success",
                "temp_dir": temp_dir,
                "size_freed_mb": round(dir_size / 1024 / 1024, 2),
                "previous_task_result": result
            }
        else:
            logger.warning(f"Temp directory not found: {temp_dir}")
            return {
                "status": "not_found",
                "temp_dir": temp_dir,
                "previous_task_result": result
            }
            
    except Exception as e:
        logger.error(f"Failed to cleanup {temp_dir}: {e}")
        return {
            "status": "failed",
            "temp_dir": temp_dir,
            "error": str(e),
            "previous_task_result": result
        }


@celery_app.task(name='workers.cleanup_old_tasks')
def cleanup_old_tasks():
    """Cleanup old Celery task results and temporary directories."""
    logger.info("Cleaning up old task results and temp directories")
    
    try:
        # Cleanup old temporary directories (older than 1 hour)
        temp_base = tempfile.gettempdir()
        cleaned_dirs = 0
        cleaned_size = 0
        
        for item in os.listdir(temp_base):
            if item.startswith('git_repo_'):
                temp_path = os.path.join(temp_base, item)
                
                try:
                    # Check if directory is older than 1 hour
                    if os.path.isdir(temp_path):
                        mtime = os.path.getmtime(temp_path)
                        age_hours = (datetime.now().timestamp() - mtime) / 3600
                        
                        if age_hours > 1:
                            # Calculate size before deletion
                            dir_size = sum(
                                os.path.getsize(os.path.join(dirpath, filename))
                                for dirpath, dirnames, filenames in os.walk(temp_path)
                                for filename in filenames
                            )
                            
                            shutil.rmtree(temp_path, ignore_errors=True)
                            cleaned_dirs += 1
                            cleaned_size += dir_size
                            logger.info(f"Cleaned up old temp directory: {temp_path} ({dir_size / 1024 / 1024:.2f} MB)")
                            
                except Exception as e:
                    logger.warning(f"Failed to cleanup {temp_path}: {e}")
        
        logger.info(f"Cleanup completed: {cleaned_dirs} directories, {cleaned_size / 1024 / 1024:.2f} MB freed")
        
        return {
            "status": "success",
            "directories_cleaned": cleaned_dirs,
            "size_freed_mb": round(cleaned_size / 1024 / 1024, 2),
            "message": "Cleanup completed"
        }
    except Exception as e:
        logger.error(f"Cleanup failed: {e}")
        return {
            "status": "failed",
            "error": str(e)
        }
