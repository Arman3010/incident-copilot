# HTTP 5xx Error Spike
Severity: high

## Symptoms
Sudden rise in HTTP 500, 502, 503 or 504 responses; error budget burning; upstream returning bad gateway or service unavailable.

## Likely causes
- Bad deploy introduced a regression
- Upstream dependency failing or timing out
- Load balancer health checks removing healthy backends
- Capacity exhausted

## Diagnosis
1. Compare the error rate start time with the latest deploy time
2. Check application logs for the stack trace behind the 5xx responses
3. Check upstream dependency health and latency
4. Review load balancer target health

## Remediation
1. Roll back the latest deploy
2. Fail over or disable the failing dependency with a fallback
3. Scale out backends
4. Open an incident and post status updates
