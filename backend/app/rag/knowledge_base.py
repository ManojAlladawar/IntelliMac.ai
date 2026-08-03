from typing import List
from backend.app.models.schemas import RAGGuideline

ENTERPRISE_KNOWLEDGE_BASE: List[RAGGuideline] = [
    RAGGuideline(
        id="RAG-001",
        category="Security & Authentication",
        title="Enterprise Auth Standard (OAuth2 & JWT)",
        content="""
        All backend APIs must enforce Stateless JWT Authentication with Bearer tokens.
        - User passwords must be hashed using bcrypt or Argon2 (salt rounds >= 12).
        - JWT payloads must contain sub, exp, iat, and user roles. Token expiration strictly 15 minutes for access tokens, 7 days for refresh tokens.
        - Role-Based Access Control (RBAC) must be enforced at API middleware level.
        - Rate limiting: Max 100 requests per minute per IP using Redis sliding window.
        """,
        applied_rules=[
            "Use OAuth2 Bearer JWT for API security",
            "Enforce bcrypt password hashing",
            "Implement RBAC authorization middleware",
            "Add rate limiting headers to REST APIs"
        ]
    ),
    RAGGuideline(
        id="RAG-002",
        category="Database Design",
        title="PostgreSQL / MongoDB Schema & Naming Rules",
        content="""
        Database tables/collections must follow standardized conventions:
        - Table/Collection names must be pluralized snake_case (e.g., users, restaurants, menu_items, order_tracks).
        - Every table must include `id` (UUIDv4 primary key), `created_at` (TIMESTAMP WITH TIMEZONE DEFAULT NOW()), and `updated_at`.
        - Foreign key constraints must be explicitly defined with ON DELETE CASCADE or ON DELETE SET NULL.
        - Indexing strategy: Indexes mandatory on foreign keys, email fields, and status flags used in query filters.
        """,
        applied_rules=[
            "Use plural snake_case for entity collections",
            "Mandatory UUIDv4 id, created_at, and updated_at fields",
            "Explicit foreign keys and query index rules"
        ]
    ),
    RAGGuideline(
        id="RAG-003",
        category="API Design Standard",
        title="RESTful API Specification & Error Format",
        content="""
        APIs must adhere to JSON:API / RESTful best practices:
        - Resource URLs must be nouns in plural form (e.g. /api/v1/orders, /api/v1/restaurants).
        - Standard HTTP status codes: 200 OK, 201 Created, 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 422 Unprocessable Entity, 500 Internal Error.
        - Uniform Error Schema: {"error": {"code": "VALIDATION_FAILED", "message": "...", "details": [...]}}.
        - Pagination mandatory for all list endpoints: limit & offset or cursor-based.
        """,
        applied_rules=[
            "Use RESTful plural resource endpoints with /api/v1 prefix",
            "Standardized error response JSON format",
            "Mandatory pagination parameters (limit, offset)"
        ]
    ),
    RAGGuideline(
        id="RAG-004",
        category="Microservice & Architecture",
        title="Event-Driven Microservice Principles",
        content="""
        Services must be decoupled using domain-driven events:
        - Asynchronous communications for order tracking, notifications, and analytics via Kafka/RabbitMQ or Async Task Queue (Celery/FastAPI BackgroundTasks).
        - Idempotent API handlers for all status update webhooks.
        - Distributed tracing: Standard `X-Correlation-ID` header propagated across all internal service calls.
        """,
        applied_rules=[
            "Decouple async operations using background event tasks",
            "Propagate X-Correlation-ID header for distributed logging",
            "Implement idempotent webhook handlers"
        ]
    ),
    RAGGuideline(
        id="RAG-005",
        category="Testing & Quality",
        title="Testing Standard & Coverage Expectations",
        content="""
        Minimum 85% code coverage for core business logic:
        - Unit tests for all service methods using PyTest / Jest.
        - Integration tests for database CRUD and API endpoints.
        - Mock external payment gateways (e.g., Stripe, Razorpay) in test suites.
        """,
        applied_rules=[
            "PyTest unit and integration tests",
            "Mock external gateway services in test suites",
            "Enforce 85%+ coverage assertion"
        ]
    )
]
