"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2025-10-06 22:44:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create repositories table
    op.create_table(
        'repositories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('repo_hash', sa.String(16), unique=True, nullable=False, index=True),
        sa.Column('repo_url', sa.String(500), nullable=False),
        sa.Column('branch', sa.String(100), default='main'),
        sa.Column('target_paths', postgresql.JSON, default=list),
        sa.Column('github_token', sa.String(500), nullable=True),
        sa.Column('last_commit_sha', sa.String(40), nullable=True),
        sa.Column('last_commit_date', sa.DateTime, nullable=True),
        sa.Column('files_count', sa.Integer, default=0),
        sa.Column('last_indexed_at', sa.DateTime, nullable=True),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Create ingestion_jobs table
    op.create_table(
        'ingestion_jobs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('task_id', sa.String(100), unique=True, nullable=False, index=True),
        sa.Column('repository_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('repo_url', sa.String(500), nullable=False),
        sa.Column('branch', sa.String(100)),
        sa.Column('target_paths', postgresql.JSON),
        sa.Column('status', sa.String(50), default='pending'),
        sa.Column('progress', sa.Integer, default=0),
        sa.Column('total_files', sa.Integer, default=0),
        sa.Column('processed_files', sa.Integer, default=0),
        sa.Column('failed_files', sa.Integer, default=0),
        sa.Column('result', postgresql.JSON, nullable=True),
        sa.Column('error_message', sa.String(1000), nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('started_at', sa.DateTime, nullable=True),
        sa.Column('completed_at', sa.DateTime, nullable=True),
    )


def downgrade() -> None:
    op.drop_table('ingestion_jobs')
    op.drop_table('repositories')
