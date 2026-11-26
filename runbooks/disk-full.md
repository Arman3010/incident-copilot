# Disk Full or No Space Left
Severity: high

## Symptoms
Writes failing with no space left on device; disk usage at 100 percent; inode exhaustion; logs or database cannot write.

## Likely causes
- Log files growing without rotation
- Old backups or temp files not cleaned
- Database WAL or binlog growth
- Core dumps accumulating

## Diagnosis
1. Run df -h and df -i to check space and inodes
2. Run du -sh on /var/log and data directories to find the largest consumers
3. Check for deleted files still held open with lsof
4. Confirm logrotate is running

## Remediation
1. Compress or delete rotated logs and old temp files
2. Fix logrotate configuration and add disk alerts at 80 percent
3. Expand the volume
4. Move backups to object storage
