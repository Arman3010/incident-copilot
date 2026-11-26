# DNS Resolution Failure
Severity: high

## Symptoms
Services cannot resolve hostnames; NXDOMAIN; temporary failure in name resolution; unknown host; intermittent timeouts to dependencies by name.

## Likely causes
- DNS server or CoreDNS pods unhealthy
- Record missing or changed
- ndots or search domain misconfiguration causing slow lookups
- Network policy blocking port 53

## Diagnosis
1. Run nslookup or dig against the failing hostname and the resolver
2. Check CoreDNS pod status and logs
3. Verify /etc/resolv.conf in the affected pod
4. Check network policies for UDP and TCP 53

## Remediation
1. Restart or scale CoreDNS
2. Restore the missing DNS record
3. Fix resolver configuration and ndots setting
4. Add a local DNS cache
