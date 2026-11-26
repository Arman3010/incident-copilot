# TLS Certificate Expired or Expiring
Severity: high

## Symptoms
TLS handshake failures; certificate has expired; x509 certificate verify failed; SSL certificate problem; browsers show a security warning.

## Likely causes
- Auto renewal job failed or was never configured
- ACME challenge failing (DNS or firewall)
- Certificate not reloaded after renewal

## Diagnosis
1. Check the expiry date with openssl s_client -connect host:443
2. Check the renewal job or cert-manager logs
3. Confirm the chain includes the intermediate certificate

## Remediation
1. Renew or issue a new certificate immediately
2. Reload the proxy or ingress to pick up the new certificate
3. Add expiry monitoring with alerts at 30 and 7 days
