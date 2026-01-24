# Scaling Guide

This guide explains how to scale ClickHouse clusters using the operator.

## Horizontal Scaling

Horizontal scaling adds or removes replicas/shard nodes.

### Prerequisites

- Kubernetes-managed cluster
- `scaling.supported: true` in config
- `kubernetes_managed: true` in config

### Scale Replicas

```bash
# Scale to 5 replicas
ch-operator scale horizontal production --replicas 5

# Scale down to 3 replicas
ch-operator scale horizontal production --replicas 3
```

### Scale Shards

```bash
# Scale to 4 shards
ch-operator scale horizontal production --shards 4
```

### Automatic Settings Update

When scaling, the operator automatically updates:
- Replica-specific settings
- Shard-specific settings
- Table settings (if `settings.managed: true`)

## Vertical Scaling

Vertical scaling changes resource allocation (CPU, memory).

### Scale Resources

```bash
# Scale CPU and memory
ch-operator scale vertical production --cpu 8 --memory 32Gi

# Scale only memory
ch-operator scale vertical production --memory 64Gi
```

### Resource Limits

The operator respects Kubernetes resource limits:

```yaml
# In your ClickHouseInstallation or Pod spec
resources:
  requests:
    cpu: 4
    memory: 16Gi
  limits:
    cpu: 8
    memory: 32Gi
```

## Scaling Plans

The operator generates scaling plans:

```bash
# Generate scaling plan (dry-run)
ch-operator scale horizontal production --replicas 5 --dry-run

# Show scaling plan
ch-operator plan show production

# Apply scaling
ch-operator scale horizontal production --replicas 5
```

## Best Practices

1. **Scale Gradually**
   - Don't scale too quickly
   - Monitor after each change
   - Allow time for data rebalancing

2. **Monitor During Scaling**
   ```bash
   # Watch cluster health
   ch-operator health production
   
   # Monitor metrics
   ch-operator metrics production
   ```

3. **Plan Scaling Windows**
   - Scale during low-traffic periods
   - Notify users of maintenance

4. **Test Scaling First**
   - Test in staging environment
   - Verify settings updates
   - Check data distribution

5. **Backup Before Scaling**
   ```bash
   ch-operator backup production --type full
   ch-operator scale horizontal production --replicas 5
   ```

## Scaling Considerations

### Replica Scaling

- **Adding replicas**: Data is replicated automatically
- **Removing replicas**: Ensure data is safe on remaining replicas
- **Replication lag**: Monitor during scaling

### Shard Scaling

- **Adding shards**: Data needs rebalancing
- **Removing shards**: Data must be migrated
- **Shard key**: Ensure proper distribution

### Resource Scaling

- **CPU scaling**: May require pod restart
- **Memory scaling**: May require pod restart
- **Disk scaling**: Usually requires manual intervention

## Monitoring Scaling

```bash
# Check cluster status
ch-operator health production

# View replication status
ch-operator dr replication production

# Check consistency
ch-operator dr consistency production

# Monitor performance
ch-operator metrics production
```

## Troubleshooting

### Scaling Fails

1. Check Kubernetes resources
2. Verify permissions
3. Check ClickHouse cluster status
4. Review operator logs

### Data Imbalance

After scaling, data may be imbalanced:

```bash
# Check data distribution
ch-operator metrics production

# Rebalance if needed (manual process)
```

### Replication Lag

During scaling, replication lag may increase:

```bash
# Monitor replication
ch-operator dr replication production

# Wait for lag to decrease
```

