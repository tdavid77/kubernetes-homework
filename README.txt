Fault Tolerance and Application Recovery - Explanations

1. What is the role of a Deployment?
A Deployment manages stateless application workloads declaratively. It defines the desired state (container image, replica count, resource limits, probes) and handles rolling updates, rollbacks, and self-healing by managing ReplicaSets.

2. What is the role of a ReplicaSet?
A ReplicaSet ensures that a specified number of identical Pod replicas are running at any given time. If a Pod fails or is manually deleted, the ReplicaSet controller detects the mismatch between the desired and actual state and immediately creates a replacement Pod.

3. What is the role of a Service?
A Service provides a stable network endpoint (fixed virtual IP and internal DNS name) and load-balances traffic across a dynamic set of Pods matching its label selector. Because Pods are ephemeral and get new IP addresses when recreated, Services decouple clients from individual Pod IPs.

4. Why does deleting a Pod not permanently break the application?
Deleting a Pod does not break the application because the ReplicaSet (managed by the Deployment) immediately schedules a new replacement Pod, and the Kubernetes Service automatically updates its endpoints to route traffic only to healthy, ready Pods (verified via the /health readiness probe).

5. What happens to the HPA replica count when a Python Pod is deleted?
When a Python Pod is deleted, the ReplicaSet immediately recreates it to maintain the current desired replica count controlled by the HPA. The HPA's target replica count does not drop below minReplicas (2); however, if the remaining Pod temporarily handles higher CPU load while the new Pod is starting, the HPA might briefly observe higher average CPU utilization.