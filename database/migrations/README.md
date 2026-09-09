# Database Migrations

This directory will contain database migration scripts managed by Alembic in later phases.

## Policy for Phase 0
- In Phase 0, no domain-specific Bitcoin schema or network observation tables are created prematurely.
- Database foundation establishes connectivity, health checks, persistence via Docker volumes, and container health orchestration.
- Schema migrations will be applied when the canonical data models are formalized in subsequent phases.
