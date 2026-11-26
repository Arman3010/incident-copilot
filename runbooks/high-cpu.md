# High CPU Utilization
Severity: high

## Symptoms
CPU saturation on a host or pod; load average above core count, request latency climbing.

## Likely causes
- Runaway loop or tight retry storm in application code
- Traffic spike beyond provisioned capacity
- Noisy neighbour or throttled CPU limits in container

## Diagnosis
1. Run top or pidstat to find the process using the most CPU
2. Check CPU throttling metrics for the container (cfs throttled periods)
3. Compare request rate with the last 24 hours to spot a traffic spike
4. Capture a profile (py-spy or perf) before restarting

## Remediation
1. Scale out replicas or raise the CPU limit
2. Roll back the most recent deploy if CPU rose right after it
3. Rate limit or shed the offending traffic
4. Restart the hot process only after a profile is captured
