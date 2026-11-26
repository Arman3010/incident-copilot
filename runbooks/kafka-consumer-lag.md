# Kafka Consumer Lag
Severity: medium

## Symptoms
Consumer group falling behind; lag growing on partitions; messages processed slowly; rebalancing loops; queue backlog increasing.

## Likely causes
- Consumers slower than producers
- Frequent rebalances caused by long processing or session timeouts
- Poison message blocking a partition
- Too few partitions or consumers

## Diagnosis
1. Run kafka-consumer-groups --describe to see lag per partition
2. Check consumer logs for rebalance and timeout messages
3. Look for one partition with stuck offset (poison message)
4. Check processing time per message

## Remediation
1. Scale consumers up to the partition count
2. Increase max.poll.interval.ms or reduce batch size
3. Move the poison message to a dead letter queue
4. Add partitions if consumers are capped
