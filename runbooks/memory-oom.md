# Out of Memory and OOM Kill
Severity: critical

## Symptoms
Container or process killed by the kernel OOM killer; exit code 137; memory usage climbing steadily until restart; java.lang.OutOfMemoryError or MemoryError in logs.

## Likely causes
- Memory leak in application (unbounded cache or list)
- Memory limit set lower than working set
- Large payload or batch loaded fully into memory

## Diagnosis
1. Check dmesg or kubectl describe pod for OOMKilled and exit code 137
2. Plot memory over time to confirm a leak pattern versus a spike
3. Take a heap dump or tracemalloc snapshot
4. Review recent changes to caching or batch sizes

## Remediation
1. Raise the memory limit temporarily to stop the crash loop
2. Bound the cache size and add eviction
3. Reduce batch size or stream the data
4. Roll back the release that introduced the growth
