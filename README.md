# Multi-Component Cloud Native Application (Kubernetes Homework)

## 1. Application Overview
This project implements a two-tier cloud-native web application deployed on Kubernetes:
- **Nginx Frontend**: Serves a static HTML interface and acts as a reverse proxy forwarding `/api/*` and `/health` requests to the Python backend via Kubernetes Service DNS.
- **Python Backend (Flask)**: Exposes `/api/message`, `/api/info`, `/api/compute`, and `/health` endpoints.
- **Python Load Generator**: Runs from the **same Docker image** as the backend (`APP_MODE=load-generator`) and sends concurrent HTTP requests to `/api/compute` to generate CPU load and trigger Horizontal Pod Autoscaling (HPA).

## 2. Architecture

```text
Browser / HTTP Client
         | (NodePort: 31777)
         v
[ Nginx Frontend Service (NodePort) ]
         |
         v
[ Nginx Frontend Deployment (1 replica) ] <--- ConfigMap (nginx.conf, index.html)
         | (http://python-backend:8080)
         v
[ Python Backend Service (ClusterIP:8080 -> 5000) ] <--- [ Python Load Generator (1 replica) ]
         |                                                       ^
         v                                                       |
[ Python Backend Deployment (2-5 replicas) ]               ConfigMap (load-generator-config)
         ^
         | (CPU target: 50%)
[ HorizontalPodAutoscaler (python-hpa) ]
```

All resources run in the `h9jywa` namespace.

## 3. Docker Image Creation
A single Docker image (`python-app/Dockerfile`, based on `python:3.12-slim`) is built for both `server` and `load-generator` modes, selected via the `APP_MODE` environment variable.

Because Docker is not available on the cluster jump host, the image is built and published automatically to GitHub Container Registry (`ghcr.io/tdavid77/python-homework:v2.0`) via GitHub Actions (`.github/workflows/build-image.yml`) whenever a `v*` tag is pushed:

```bash
git tag v1.0
git push origin v1.0
```

Local build equivalent:
```bash
docker build -t ghcr.io/tdavid77/python-homework:1.0 ./python-app
```

## 4. Kubernetes Deployment
All manifests are located in the `k8s/` directory. To deploy manually:

```bash
kubectl create namespace h9jywa --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f k8s/
kubectl get all -n h9jywa
```

## 5. Load Generation
The load generator is configured via `load-generator-config` ConfigMap:
- `BACKEND_URL`: Target Service URL (`http://python-backend:8080`)
- `REQUEST_INTERVAL`: Delay between request batches (seconds)
- `COMPUTE_DURATION`: Duration of each `/api/compute` call (seconds)
- `CONCURRENT_REQUESTS`: Number of parallel requests per batch

Three workload profiles were tested (restarting the Deployment with `kubectl rollout restart deployment/python-load-generator -n h9jywa` after each ConfigMap change):
- **Low load**: interval `20`, duration `1`, concurrency `1`
- **Medium load**: interval `5`, duration `3`, concurrency `2`
- **High load**: interval `1`, duration `10`, concurrency `10`

## 6. Resource Management
Configured requests and limits:

| Component | CPU Request | CPU Limit | Memory Request | Memory Limit |
| :--- | :--- | :--- | :--- | :--- |
| Python Backend | 100m | 500m | 128Mi | 256Mi |
| Nginx Frontend | 50m | 250m | 64Mi | 128Mi |
| Load Generator | 50m | 200m | 64Mi | 128Mi |

**Resource Management Questions:**
1. **Difference between CPU requests and CPU limits:** A CPU request is the guaranteed minimum amount of CPU reserved for a container by the Kubernetes scheduler. A CPU limit is the maximum amount of CPU the container is allowed to use.
2. **What happens when a container exceeds its CPU limit:** CPU is a compressible resource; the container is not killed, but the Linux kernel throttles its CPU time.
3. **What happens when a container exceeds its memory limit:** Memory is non-compressible; the container is terminated by the kernel OOM (Out-Of-Memory) killer (`OOMKilled`), and Kubernetes restarts it according to the restart policy.
4. **Why are CPU requests important for HPA:** HPA calculates CPU utilization percentage relative to the container's **CPU request** (not the limit). Without a CPU request, HPA cannot compute percentage utilization and cannot scale.
5. **Which component consumes most CPU during high load:** The **Python backend** pods, because they execute the CPU-intensive prime number calculations on `/api/compute`.

## 7. Horizontal Pod Autoscaling (HPA)
`python-hpa` (`autoscaling/v2`) targets the `python-backend` Deployment with `minReplicas: 2`, `maxReplicas: 5`, and `averageUtilization: 50` (50% of the `100m` CPU request, i.e., `50m` average per pod).
- **Scale up:** Under high load, backend CPU usage rises well above 50m/pod, causing HPA to scale replicas up to 5.
- **Scale down:** After lowering the load, CPU drops below the threshold and HPA scales back down to 2 replicas after the stabilization window (~5 minutes).

## 8. Fault Tolerance
Both a `python-backend` Pod and the `nginx-frontend` Pod were manually deleted using `kubectl delete pod`. In both cases, Kubernetes immediately scheduled replacement Pods, and the application remained accessible through the Nginx NodePort Service. Detailed theoretical answers are provided in `README.txt`.

## 9. Helm
The entire application is packaged as a Helm chart in `helm/webapp/` (chart name: `h9jywahw`) and automated with `deploy.sh`.

```bash
# Validate and render templates
helm lint ./helm/webapp
helm template webapp ./helm/webapp --namespace h9jywa

# Install or upgrade
./deploy.sh

# Inspect release
helm list -n h9jywa
helm status webapp -n h9jywa
helm get values webapp -n h9jywa

# Uninstall
helm uninstall webapp -n h9jywa
```

**Uninstall behavior:** `helm uninstall` removes all Kubernetes resources managed by the release (Deployments, Services, HPA, ConfigMaps, and their Pods), while the `h9jywa` namespace itself is preserved because it was created via `--create-namespace` rather than as a chart resource.

## 10. Test Results


### Working Nginx Frontend & Backend Communication
```text
# curl http://10.254.3.176:31777/api/message
# curl http://10.254.3.176:31777/api/info (többször, különböző hostname-ekkel)
```

### CPU Consumption During Load Generation
```text
# kubectl top pods -n h9jywa
```

### HPA Scale-Up (2 -> 5) and Scale-Down (5 -> 2)
```text
# kubectl get hpa -n h9jywa
# kubectl describe hpa python-hpa -n h9jywa
```

### Helm Installation and Upgrade
```text
# ./deploy.sh
# helm list -n h9jywa
# helm status webapp -n h9jywa
```