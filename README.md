# Kubernetes Model Serving: KServe vs Ray Serve vs BentoML

A comparative deployment and benchmarking project evaluating **KServe**,
**Ray Serve**, and **BentoML** on a local Kubernetes cluster using the
same scikit-learn classification model.

## Project Overview

The project deploys the same breast cancer classification model through
three model-serving frameworks and compares:

-   Kubernetes deployment and service configuration
-   Prediction API compatibility and correctness
-   Sequential HTTP inference latency
-   Cached-image pod replacement time
-   Framework capabilities and evaluation limitations

This is a local development benchmark, not a production performance
certification.

## Tested Environment

  Component              Version / Configuration
  ---------------------- -----------------------------------------
  Host                   Apple Silicon Mac
  Memory                 8 GB
  Kubernetes             OrbStack Kubernetes (K3s), v1.36.5+orb1
  Architecture           ARM64
  KServe                 v0.21.0
  KubeRay operator       v1.7.0
  Ray                    2.52.0
  BentoML                1.4.40
  Python model runtime   Python 3.11
  scikit-learn           1.5.2

KServe was tested in Standard mode. Knative, Istio, and a service mesh
were not installed. The cluster was a single-node local environment.

## Repository Structure

``` text
kubernetes-model-serving/
├── benchmarks/
│   ├── results/
│   ├── bentoml-inference.sh
│   ├── bentoml-cold-start.sh
│   ├── kserve-inference.sh
│   ├── kserve-cold-start.sh
│   ├── ray-serve-inference.sh
│   └── ray-serve-cold-start.sh
├── bentoml/
│   ├── app/
│   └── manifests/
├── common/
├── kserve/
│   └── manifests/
├── models/
├── ray-serve/
│   ├── app/
│   └── manifests/
├── reports/
│   └── comparison-report.md
└── scripts/
```

## Common Model and API

All three implementations use the same scikit-learn Pipeline:

-   `StandardScaler`
-   `LogisticRegression`
-   30 input features

Model evaluation on the held-out test set:

  Metric        Result
  ----------- --------
  Accuracy      98.25%
  Precision     98.61%
  Recall        98.61%
  F1 score      98.61%

These metrics describe the classifier, not the serving frameworks.

### Prediction request

All implementations use the same top-level `instances` request
structure:

``` json
{
  "instances": [
    [17.99, 10.38, 122.8, 1001, 0.1184, 0.2776, 0.3001, 0.1471, 0.2419, 0.07871, 1.095, 0.9053, 8.589, 153.4, 0.006399, 0.04904, 0.05373, 0.01587, 0.03003, 0.006193, 25.38, 17.33, 184.6, 2019, 0.1622, 0.6656, 0.7119, 0.2654, 0.4601, 0.1189]
  ]
}
```

Expected response:

``` json
{
  "predictions": [0]
}
```

## Deployment

Run commands from the repository root. The manifests and application
images were tested in the OrbStack Kubernetes environment described
above.

### 1. KServe

KServe prerequisites:

-   KServe v0.21.0 installed in Standard mode
-   cert-manager installed
-   The `kserve-sklearnserver` runtime configured
-   The model PVC and model artifact transfer completed

Apply the model storage and InferenceService manifests:

``` bash
kubectl apply -f kserve/manifests/model-pvc.yaml
kubectl apply -f kserve/manifests/model-transfer.yaml
kubectl apply -f kserve/manifests/inference-service.yaml
```

Check deployment status:

``` bash
kubectl get inferenceservice -n kserve
kubectl get pods -n kserve
```

The InferenceService is named `breast-cancer-classifier`.

### 2. Ray Serve

Build the Ray Serve application image from its application directory:

``` bash
docker build -t breast-cancer-ray-serve:v3 ray-serve/app
```

Apply the RayService manifest:

``` bash
kubectl apply -f ray-serve/manifests/rayservice.yaml
```

Check status:

``` bash
kubectl get rayservices -n ray-serve
kubectl get pods -n ray-serve
```

The KubeRay operator must already be installed in the cluster. The
RayService manifest defines the Ray Serve application deployment.

### 3. BentoML

Build the BentoML application image:

``` bash
docker build -t breast-cancer-bentoml:v3 bentoml/app
```

Create the namespace and deploy the service:

``` bash
kubectl create namespace bentoml --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f bentoml/manifests/deployment.yaml
kubectl apply -f bentoml/manifests/service.yaml
```

Check status:

``` bash
kubectl get pods -n bentoml
kubectl get services -n bentoml
```

The deployment uses the local image with
`imagePullPolicy: IfNotPresent`.

> **Important:** These deployment commands assume the required
> operators, runtimes, model storage, and local container images are
> already available. They are not a one-command installation of all
> framework prerequisites.

## Accessing the Prediction APIs

Use separate terminal sessions for port-forwarding. Keep each
port-forward process running while sending requests.

### KServe

``` bash
kubectl port-forward -n kserve svc/breast-cancer-classifier-predictor 8080:80
```

### Ray Serve

``` bash
kubectl port-forward -n ray-serve svc/breast-cancer-ray 8001:8000
```

### BentoML

``` bash
kubectl port-forward -n bentoml svc/breast-cancer-bentoml 8002:80
```

Service names and ports should be checked against the live cluster if
manifests have been changed.

### Inference endpoints

The prediction route used by the project is:

``` text
/v1/models/breast-cancer-classifier:predict
```

For example, after starting the relevant port-forward, send the common
JSON request to the corresponding local port:

``` bash
curl -X POST http://localhost:8002/v1/models/breast-cancer-classifier:predict \
  -H 'Content-Type: application/json' \
  -d @request.json
```

For KServe and Ray Serve, use their respective forwarded local ports.
The request body must contain the same 30-feature `instances` payload
shown above.

## Benchmarks

Benchmark scripts and captured outputs are stored under `benchmarks/`.

The inference tests used 30 sequential HTTP requests through Kubernetes
port-forwarding. Reported latency includes HTTP round-trip overhead and
is not isolated model execution time.

Run the relevant script from the repository root after its service is
deployed and its required port-forward is active:

``` bash
bash benchmarks/kserve-inference.sh
bash benchmarks/ray-serve-inference.sh
bash benchmarks/bentoml-inference.sh
```

Pod replacement scripts measure the time for a replacement pod to become
Ready:

``` bash
bash benchmarks/kserve-cold-start.sh
bash benchmarks/ray-serve-cold-start.sh
bash benchmarks/bentoml-cold-start.sh
```

The replacement measurements used cached container images. They are not
scale-to-zero measurements and do not measure end-to-end prediction
recovery.

Captured benchmark outputs are in:

``` text
benchmarks/results/
```

## Benchmark Results

### Sequential inference latency

All-request results from the recorded 30-request runs:

  Framework     Mean (ms)   Median (ms)   P95 (ms)
  ----------- ----------- ------------- ----------
  KServe            15.66          6.89      21.22
  Ray Serve         13.84          8.51      36.39
  BentoML           10.04          7.91      15.22

Warm-request results, excluding the first request:

  Framework     Mean (ms)   Median (ms)   P95 (ms)
  ----------- ----------- ------------- ----------
  KServe             7.96          6.80      17.74
  Ray Serve         10.94          8.49      33.66
  BentoML            8.47          7.89      14.69

### 1,000-request sequential inference

Each run completed 1,000 sequential requests. Ray Serve results are
reported separately for the port-forwarded and in-cluster service routes.

| Framework / route | Mean (ms) | Median (ms) | P95 (ms) | P99 (ms) | N |
| --- | ---: | ---: | ---: | ---: | ---: |
| KServe | 11.492 | 8.713 | 27.855 | 60.913 | 1000 |
| Ray Serve — port-forwarded | 15.035 | 9.422 | 33.363 | 101.023 | 1000 |
| Ray Serve — in-cluster | 4.266 | 2.947 | 6.062 | 18.812 | 1000 |
| BentoML | 11.445 | 8.488 | 27.360 | 60.532 | 1000 |

The in-cluster Ray Serve run had a lower mean latency than the
port-forwarded run. This indicates access-path overhead, but does not
isolate port-forwarding overhead: the runs were not simultaneous and
may differ in other conditions.

### Cached-image pod replacement

  Framework     Replacement time Measured component
  ----------- ------------------ ---------------------
  KServe          13.842 seconds Predictor pod
  Ray Serve           87 seconds Ray head pod
  BentoML             14 seconds BentoML serving pod

The Ray measurement is for the Ray head pod, while KServe and BentoML
measurements are for their serving pods. These are not strictly
equivalent measurements.

The replacement scripts measure Kubernetes pod readiness, not the time until
the service successfully handles a prediction. Because the images were cached,
these results do not include image-pull time. The interval between pod readiness
and successful prediction recovery was not measured, so these timings should
not be interpreted as end-to-end cold-start latency.

For Ray Serve, a configuration update triggered a Serve replica replacement.
The measured interval from applying the update until a new replica became
`ALIVE` and a prediction succeeded was **8.55 seconds**. This includes the
configuration update and prediction recovery; it is not an isolated replica
startup duration. The original configuration was restored, and service health
and prediction success were verified afterward. This is separate from the
Ray head-pod readiness measurement above.

## Steady-state Resource Usage

Point-in-time pod usage snapshot with KServe, Ray Serve, and BentoML
running in the single-node local cluster:

| Serving workload | CPU | Memory |
| --- | ---: | ---: |
| KServe predictor | 20m | 190Mi |
| Ray Serve head pod | 349m | 1762Mi |
| BentoML pod | 14m | 185Mi |

These readings were captured sequentially and are not a controlled
performance comparison. Ray's measurement is for its head pod, including
control-plane work; it is not an isolated Serve replica measurement.

## Evaluation Limitations

The following capabilities were not demonstrated in this environment:

-   **Autoscaling:** KServe HPA was validated with CPU metrics and scaled
    from 1 to 3 desired replicas under load. The third pod could not be
    scheduled because of insufficient node memory. The configured maximum
    was reduced to 2, and both predictor replicas became ready. Ray Serve
    dynamic scaling and BentoML HPA scaling were not validated.
-   **Scale-to-zero:** Not tested. KServe used Standard mode without
    Knative.
-   **GPU sharing and NVIDIA MIG:** Not tested; the local Apple Silicon
    environment did not provide an NVIDIA GPU.
-   **Architecture:** Benchmarks were run on an ARM64 Apple Silicon host. Results may differ on x86_64 production hardware and should not be treated as directly comparable.
-   **Canary deployment:** Not tested.
-   **A/B traffic splitting:** Not tested.
-   **Concurrent performance benchmarking:** Not tested; inference benchmarks
    were run sequentially. All three framework deployments were running
    simultaneously for the resource-usage snapshot. Concurrent load was used
    only to validate KServe HPA behavior, not to compare serving performance.
-   **Production cluster behavior:** Not tested; the environment was a
    single-node local cluster.

The benchmark sample is small and environment-specific. It does not
establish a universal performance winner.

## Detailed Report

See [`reports/comparison-report.md`](reports/comparison-report.md) for
the full methodology, results, feature evaluation, resource
observations, limitations, and conclusion.

## Cleanup

Delete the application workloads when you need to free local cluster
resources:

``` bash
kubectl delete -f kserve/manifests/inference-service.yaml
kubectl delete -f ray-serve/manifests/rayservice.yaml
kubectl delete -f bentoml/manifests/deployment.yaml
kubectl delete -f bentoml/manifests/service.yaml
```

This does not uninstall KServe, the KubeRay operator, cert-manager, or
other cluster-level components. Review persistent volumes and namespaces
separately before removing them.
