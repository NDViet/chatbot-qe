#!/usr/bin/env python3
"""
Test script for Git ingestion worker.

Usage:
    python test_worker.py --repo-url https://github.com/user/repo --token ghp_xxx
"""

import argparse
import time
import sys
from typing import Optional

from workers.git_ingestion_worker import ingest_git_repository
from workers.celery_app import celery_app


def test_ingestion(
    repo_url: str,
    github_token: Optional[str] = None,
    target_paths: Optional[list] = None,
    branch: str = "main"
):
    """
    Test Git repository ingestion.
    
    Args:
        repo_url: Repository URL
        github_token: GitHub PAT
        target_paths: Paths to process
        branch: Branch name
    """
    print("=" * 80)
    print("Git Ingestion Worker Test")
    print("=" * 80)
    print(f"\nRepository: {repo_url}")
    print(f"Branch: {branch}")
    print(f"Target paths: {target_paths or ['.']}")
    print(f"Token provided: {'Yes' if github_token else 'No'}")
    print("\n" + "-" * 80)
    
    # Queue task
    print("\n[1/5] Queuing ingestion task...")
    try:
        task = ingest_git_repository.delay(
            repo_url=repo_url,
            github_token=github_token,
            target_paths=target_paths,
            branch=branch,
            incremental=False  # Full ingestion for testing
        )
        print(f"✓ Task queued successfully")
        print(f"  Task ID: {task.id}")
    except Exception as e:
        print(f"✗ Failed to queue task: {e}")
        return False
    
    # Wait for task to start
    print("\n[2/5] Waiting for task to start...")
    max_wait = 30
    waited = 0
    while task.state == 'PENDING' and waited < max_wait:
        time.sleep(1)
        waited += 1
        print(f"  Waiting... ({waited}s)", end='\r')
    
    if task.state == 'PENDING':
        print(f"\n✗ Task did not start after {max_wait}s")
        print("  Check if worker is running: docker-compose ps worker")
        return False
    
    print(f"\n✓ Task started (state: {task.state})")
    
    # Monitor progress
    print("\n[3/5] Monitoring progress...")
    last_progress = 0
    while task.state in ['PROGRESS', 'STARTED']:
        info = task.info or {}
        
        if isinstance(info, dict):
            status = info.get('status', 'Processing')
            current = info.get('current', 0)
            total = info.get('total', 100)
            
            if current != last_progress:
                print(f"  {status}: {current}/{total} ({current}%)")
                last_progress = current
        
        time.sleep(2)
    
    # Check result
    print("\n[4/5] Checking result...")
    
    if task.state == 'SUCCESS':
        result = task.result
        print("✓ Task completed successfully!")
        print("\nResult:")
        print(f"  Status: {result.get('status')}")
        print(f"  Commit: {result.get('commit', 'N/A')[:12]}...")
        print(f"  Files processed: {result.get('files_processed', 0)}")
        print(f"  Files failed: {result.get('files_failed', 0)}")
        print(f"  Total files: {result.get('total_files', 0)}")
        
        if result.get('message'):
            print(f"  Message: {result.get('message')}")
        
        return True
        
    elif task.state == 'FAILURE':
        print(f"✗ Task failed!")
        print(f"  Error: {task.info}")
        return False
        
    else:
        print(f"✗ Unexpected task state: {task.state}")
        return False


def check_prerequisites():
    """Check if all prerequisites are met."""
    print("\n[5/5] Checking prerequisites...")
    
    issues = []
    
    # Check Redis connection
    try:
        from redis import Redis
        redis_client = Redis.from_url('redis://localhost:6379/0')
        redis_client.ping()
        print("  ✓ Redis connection OK")
    except Exception as e:
        print(f"  ✗ Redis connection failed: {e}")
        issues.append("Redis not accessible")
    
    # Check Weaviate connection
    try:
        from workers.vector_store_manager import VectorStoreManager
        vector_store = VectorStoreManager()
        if vector_store.health_check():
            print("  ✓ Weaviate connection OK")
        else:
            print("  ✗ Weaviate health check failed")
            issues.append("Weaviate not healthy")
    except Exception as e:
        print(f"  ✗ Weaviate connection failed: {e}")
        issues.append("Weaviate not accessible")
    
    # Check OpenAI API key
    import os
    if os.getenv('OPENAI_API_KEY'):
        print("  ✓ OpenAI API key configured")
    else:
        print("  ✗ OpenAI API key not set")
        issues.append("OPENAI_API_KEY not set")
    
    # Check database connection
    try:
        from app.db.session import get_db
        db = next(get_db())
        db.execute("SELECT 1")
        print("  ✓ Database connection OK")
    except Exception as e:
        print(f"  ✗ Database connection failed: {e}")
        issues.append("Database not accessible")
    
    if issues:
        print("\n⚠ Prerequisites check failed:")
        for issue in issues:
            print(f"  - {issue}")
        return False
    
    print("\n✓ All prerequisites met")
    return True


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Test Git ingestion worker')
    parser.add_argument('--repo-url', required=True, help='GitHub repository URL')
    parser.add_argument('--token', help='GitHub Personal Access Token')
    parser.add_argument('--paths', help='Comma-separated target paths (e.g., docs/,guides/)')
    parser.add_argument('--branch', default='main', help='Branch to clone (default: main)')
    parser.add_argument('--skip-checks', action='store_true', help='Skip prerequisite checks')
    
    args = parser.parse_args()
    
    # Parse target paths
    target_paths = None
    if args.paths:
        target_paths = [p.strip() for p in args.paths.split(',')]
    
    # Check prerequisites
    if not args.skip_checks:
        if not check_prerequisites():
            print("\n❌ Prerequisites check failed. Fix issues and try again.")
            print("   Or use --skip-checks to skip this check.")
            sys.exit(1)
    
    # Run test
    success = test_ingestion(
        repo_url=args.repo_url,
        github_token=args.token,
        target_paths=target_paths,
        branch=args.branch
    )
    
    print("\n" + "=" * 80)
    if success:
        print("✅ Test completed successfully!")
        print("\nNext steps:")
        print("  1. Check Flower UI: http://localhost:5555")
        print("  2. Query the chatbot to test indexed documents")
        print("  3. Check vector store: curl http://localhost:8080/v1/schema")
    else:
        print("❌ Test failed!")
        print("\nTroubleshooting:")
        print("  1. Check worker logs: docker-compose logs -f worker")
        print("  2. Check Redis: docker-compose exec redis redis-cli ping")
        print("  3. Check Weaviate: curl http://localhost:8080/v1/.well-known/ready")
        print("  4. Verify GitHub token has correct permissions")
    print("=" * 80)
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
