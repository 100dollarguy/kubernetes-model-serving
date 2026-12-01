# Kubernetes Model Serving: KServe vs Ray Serve vs BentoML

## 1. Executive Summary

This project evaluates three model-serving frameworks deployed on
Kubernetes:

-   KServe
-   Ray Serve using KubeRay
-   BentoML

All three frameworks successfully deployed and served the same
scikit-learn classification model. Each accepted the same 30-feature
prediction input and returned the expected prediction.

The evaluation covers Kubernetes deployment, functional inference,
sequential HTTP latency, and cached-image pod replacement.

The results represent a local development environment and should not be
interpreted as a universal performance ranking.

## 2. Test Environment

  Component                 Configuration
  ------------------------- ---------------------------
  Host                      Apple Silicon Mac
  Physical memory           8 GB
  Kubernetes distribution   OrbStack Kubernetes (K3s)
  Kubernetes version        v1.36.5+orb1
  Node                      orbstack
  Architecture              ARM64
  Container runtime         Docker
  Storage class             local-path
  KServe                    v0.21.0
  KubeRay operator          v1.7.0
  Ray                       2.52.0
  BentoML                   1.4.40
  Python model runtime      Python 3.11
  scikit-learn              1.5.2

KServe was installed in Standard deployment mode. Knative, Istio, and a
service mesh were not installed.

The cluster is a single-node local development environment, not a
production multi-node Kubernetes cluster.

## 3. Common Model

All frameworks used the same breast cancer classification model.

  Property                                      Value
  --------------------------------------------- -------------------------------------
  Model name                                    breast-cancer-classifier
  Framework                                     scikit-learn
  Estimator                                     StandardScaler + LogisticRegression
  Feature count                                 30
  Training samples                              455
  Testing samples                               114
  Python version used for compatible artifact   3.11.16
  scikit-learn version                          1.5.2

### Model evaluation metrics

  Metric        Result
  ----------- --------
  Accuracy      98.25%
  Precision     98.61%
  Recall        98.61%
  F1 score      98.61%

These are model evaluation results, not serving-framework performance
metrics.

### Prediction contract

All three frameworks were tested with the same top-level `instances`
input.

Example request:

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

All three implementations returned HTTP 200 and the expected prediction
for this test input.

## 4. Framework Implementations

### 4.1 KServe

-   Installed KServe v0.21.0.
-   Used Standard deployment mode.
-   Installed the scikit-learn serving runtime.
-   Stored the model artifact on a Kubernetes PersistentVolumeClaim.
-   Deployed an InferenceService named `breast-cancer-classifier`.
-   Validated inference through the predictor service using
    port-forwarding.

The KServe predictor was successfully deployed and returned the expected
prediction.

An HPA was created with a CPU utilization target of 80%. However, the
Kubernetes Metrics API was unavailable. CPU utilization was therefore
reported as unknown, and autoscaling behavior could not be validated.

### 4.2 Ray Serve

-   Installed KubeRay operator v1.7.0.
-   Used Ray 2.52.0.
-   Built an ARM64-compatible Ray Serve container.
-   Deployed the application using a KubeRay RayService.
-   Configured one Ray Serve replica and zero worker replicas.
-   Validated the health and prediction endpoints through the Kubernetes
    service.

The Ray Serve application became healthy and returned the expected
prediction.

The constrained local node required memory-resource adjustments during
deployment. An earlier Ray head pod was removed after a replacement
cluster was created.

### 4.3 BentoML

-   Used BentoML 1.4.40.
-   Built an ARM64-compatible container.
-   Implemented a class-based BentoML service.
-   Exposed the common prediction route.
-   Deployed one replica using a Kubernetes Deployment and ClusterIP
    Service.
-   Validated health and inference through Kubernetes port-forwarding.

The BentoML deployment became Ready and returned the expected
prediction.

## 5. Inference Latency Benchmark

### Methodology

-   30 sequential HTTP requests per framework.
-   Same model and prediction input.
-   Requests sent through Kubernetes port-forwarding.
-   No concurrent load generation.
-   Measurements represent HTTP round-trip time, not isolated model
    execution time.
-   P95 uses the nearest-rank method.
-   All-request statistics include the first request.
-   Warm-request statistics exclude request 1.

### All-request results

  Framework     Mean (ms)   Median (ms)   P95 (ms)   Min (ms)   Max (ms)
  ----------- ----------- ------------- ---------- ---------- ----------
  KServe            15.66          6.89      21.22       5.01     238.77
  Ray Serve         13.84          8.51      36.39       7.16      97.78
  BentoML           10.04          7.91      15.22       5.60      55.68

### Warm-request results

Request 1 is excluded from these results.

  Framework     Mean (ms)   Median (ms)   P95 (ms)
  ----------- ----------- ------------- ----------
  KServe             7.96          6.80      17.74
  Ray Serve         10.94          8.49      33.66
  BentoML            8.47          7.89      14.69

### Interpretation

In this run, BentoML recorded the lowest observed all-request mean and
P95. KServe recorded the lowest median latency. Ray Serve recorded the
highest warm-request P95.

These differences are observations from one small sequential benchmark.
They do not establish that one framework is universally faster.

The first request was a substantial outlier for all three frameworks.
More repetitions, controlled concurrency, resource isolation, and longer
test duration would be required for a statistically stronger performance
comparison.

## 6. Pod Replacement Measurements

### Methodology

The test deleted a running serving pod and measured the time until its
replacement pod became Ready.

Images were already cached locally. These measurements do not include a
fresh image pull.

  Framework     Replacement time Measured component
  ----------- ------------------ ---------------------
  KServe          13.842 seconds Predictor pod
  Ray Serve           39 seconds Ray head pod
  BentoML             14 seconds BentoML serving pod

### Limitations

These measurements are not perfectly equivalent.

-   KServe and BentoML measured their serving pods.
-   Ray Serve measured its Ray head pod.
-   The test measured Kubernetes pod readiness, not the time until a
    successful prediction was available after replacement.
-   The image was cached.

Therefore, these values must not be presented as directly equivalent
framework cold-start times.

They are cached-image pod replacement measurements, not scale-from-zero
measurements.

## 7. Feature Evaluation

  -----------------------------------------------------------------------
  Capability        KServe            Ray Serve         BentoML
  ----------------- ----------------- ----------------- -----------------
  Kubernetes        Tested            Tested through    Tested
  deployment                          KubeRay           

  Model inference   Tested            Tested            Tested

  Common            Tested            Tested            Tested
  input/output                                          
  contract                                              

  Sequential        Tested            Tested            Tested
  latency benchmark                                     

  Pod replacement   Tested            Tested            Tested
  measurement                                           

  Autoscaling with  Not validated     Not validated     Not validated
  live metrics                                          

  Scale-to-zero     Not tested        Not tested        Not tested

  GPU sharing /     Not tested        Not tested        Not tested
  NVIDIA MIG                                            

  Canary deployment Not tested        Not tested        Not tested

  A/B traffic       Not tested        Not tested        Not tested
  splitting                                             
  -----------------------------------------------------------------------

### Autoscaling

KServe created an HPA with a CPU target, but the Metrics API was
unavailable. The HPA displayed unknown CPU utilization. No successful
scaling event was demonstrated.

Ray Serve was configured with one deployment replica and no worker
replicas. Dynamic replica scaling was not benchmarked.

BentoML was deployed with one Kubernetes replica. No HPA or scaling test
was performed.

### Scale-to-zero

Scale-to-zero was not tested.

KServe was deployed in Standard mode without Knative. The deployment
used one minimum replica.

No scale-to-zero result should be inferred from the pod replacement
tests.

### GPU sharing and MIG

GPU sharing and NVIDIA Multi-Instance GPU (MIG) were not tested. The
local environment used Apple Silicon and did not provide an NVIDIA GPU
or MIG-capable device.

### Canary and A/B testing

No canary deployment or A/B traffic-splitting experiment was
implemented. These remain future evaluation work.

## 8. Resource and Operational Observations

The local Kubernetes cluster had limited memory and CPU capacity.

During the final environment check:

-   CPU requests: 650m (8% of allocatable CPU).
-   Memory requests: 1694Mi (42% of allocatable memory).
-   Memory limits: 2476Mi (62% of allocatable memory).

KServe and Ray Serve application workloads were removed after their
tests to conserve resources. Their manifests and benchmark results were
retained.

The KServe controller, KubeRay operator, cert-manager, and BentoML
serving workload remained running at the final environment check.

## 9. Project Structure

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
└── scripts/
```

## 10. Conclusion

All three frameworks successfully served the same scikit-learn model on
a local Kubernetes cluster.

The experiment demonstrated working deployments, a common prediction
contract, sequential latency measurements, and cached-image pod
replacement measurements.

The results show differences in observed latency and operational
behavior in this particular environment. They are not sufficient to
declare a universal winner.

A more complete production-oriented evaluation should include:

-   A multi-node Kubernetes environment.
-   Repeated benchmarks and confidence intervals.
-   Concurrent and sustained-load testing.
-   Working Kubernetes metrics collection.
-   Validated horizontal autoscaling.
-   Scale-to-zero and wake-up testing.
-   NVIDIA GPU and MIG testing on compatible hardware.
-   Canary and A/B traffic-routing experiments.
-   End-to-end readiness and prediction recovery measurements.

The project therefore provides a functional comparative deployment and
baseline benchmark, with clearly documented areas that remain untested.
