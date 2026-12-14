# AI10 Production AI Service - Runbook

## 1. Service Overview
FastAPI-based AI service with API-key authentication, rate limiting, request timeouts, primary and fallback models, and graceful degradation.

## 2. Health Monitoring
- Health endpoint: GET /health
- Metrics endpoint: GET /metrics
- Monitor HTTP 5xx errors, HTTP 429 responses, request latency, and degraded responses.

## 3. Alert Conditions
- Repeated 5xx errors: investigate service and model availability.
- Repeated 429 errors: inspect traffic and rate limits.
- Increased degraded responses: check model API availability and credentials.
- Health endpoint failure: investigate container and application logs.

## 4. Incident Response
1. Check GET /health.
2. Inspect Docker logs using docker logs <container_name>.
3. Check API credentials and model availability.
4. Verify rate-limit and timeout settings.
5. Run pytest -q after applying a fix.

## 5. Model Rollback
Model versions are controlled through environment variables:
- GROQ_PRIMARY_MODEL
- GROQ_FALLBACK_MODEL

To roll back, set these variables to the last known working model IDs and restart the service.

## 6. Prompt Rollback
Keep approved prompt versions under version control.
Revert the prompt file or commit to the last stable version, run tests, and redeploy.

## 7. Deployment Rollback
1. Stop the faulty container.
2. Run the previous known-good Docker image.
3. Verify GET /health.
4. Test the authenticated /ask endpoint.
5. Record the incident and resolution.

## 8. Security
- Use a strong AI_SERVICE_API_KEY.
- Store GROQ_API_KEY as a secret.
- Never commit .env files or credentials.
- Replace the local development API key before production deployment.
