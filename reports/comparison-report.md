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

## 11. Production Model-Serving Research

This section compares the production capabilities requested in the
internship brief. It distinguishes documented framework capabilities
from features experimentally validated in this project. The local
experiment did not test autoscaling, scale-to-zero, GPU/MIG, canary
traffic, or A/B traffic splitting.

### 11.1 Autoscaling and Scale-to-Zero

Autoscaling adjusts the number of serving replicas in response to
workload demand. Scale-to-zero is a special case in which the serving
workload is reduced to zero replicas during idle periods and started
again when a request arrives.

  -----------------------------------------------------------------------
  Framework               Autoscaling approach    Scale-to-zero
                                                  considerations
  ----------------------- ----------------------- -----------------------
  KServe                  Uses Kubernetes serving KServe's
                          resources and an        serverless/Knative
                          autoscaler. Depending   deployment mode
                          on deployment mode, it  supports scale-to-zero
                          can use                 when configured with a
                          request/concurrency     zero minimum replica
                          metrics or other        count. Standard mode
                          supported metrics.      does not provide the
                          Standard mode can use   same Knative
                          Kubernetes scaling      request-driven
                          mechanisms, while       scale-to-zero behaviour
                          serverless mode         by default.
                          integrates with
                          Knative.

  Ray Serve               Has a Serve-level       Serve deployment
                          autoscaler that adjusts autoscaling supports
                          deployment replicas     `min_replicas: 0` in
                          using ongoing-request   its autoscaling
                          and queue demand.       configuration. This is
                          KubeRay can separately  distinct from scaling
                          adjust Ray worker Pods  the Ray cluster's
                          based on Ray resource   worker Pods and from
                          demand.                 scaling the Kubernetes
                                                  nodes themselves.

  BentoML                 BentoML's serving       BentoCloud documents
                          platform supports       scale-to-zero by
                          concurrency-based       setting the minimum
                          scaling. Kubernetes     replica count to zero
                          deployments can also    and waking the service
                          use Kubernetes-native   on incoming requests.
                          autoscaling when        This managed-platform
                          suitable metrics and    capability should not
                          resource requests are   be assumed to exist
                          configured.             automatically in a
                                                  self-managed Kubernetes
                                                  Deployment.
  -----------------------------------------------------------------------

**Operational trade-offs**

-   Scale-to-zero can reduce idle compute cost, especially for
    infrequently used models.
-   The first request after an idle period may incur startup, model
    loading, image availability, and readiness delays.
-   Keeping a minimum replica avoids most wake-up latency but consumes
    resources while idle.
-   Autoscaling is only reliable when metrics, requests/limits,
    readiness probes, and capacity planning are correctly configured.
-   Replica scaling and cluster-node scaling are separate control loops.
    Adding replicas does not guarantee that the Kubernetes cluster has
    enough CPU, memory, or GPU capacity.

**What this project validated:** KServe had an HPA configured with an
80% CPU target, but the Metrics API returned unknown CPU values. Ray
Serve ran with one Serve replica and zero worker replicas; dynamic
scaling was not tested. BentoML ran with one Kubernetes replica and no
scaling test. No scale-to-zero test was performed.

### 11.2 GPU Sharing and NVIDIA MIG

GPU scheduling is important for inference workloads whose model
execution benefits from GPU acceleration. Kubernetes exposes GPUs
through device plugins, commonly using resources such as
`nvidia.com/gpu`. A serving framework can request GPU resources, but the
Kubernetes node must have a compatible GPU, driver, container runtime
configuration, and device plugin.

**GPU sharing** means allowing multiple workloads to use the same
physical GPU. Depending on the platform and mechanism, this may be
achieved through time-slicing, fractional logical resource allocation,
or hardware partitioning. A fractional scheduler reservation does not
itself guarantee memory isolation or hardware-level partitioning.

**NVIDIA Multi-Instance GPU (MIG)** partitions supported NVIDIA GPUs
into hardware-isolated GPU instances. Kubernetes can expose configured
MIG instances as schedulable resources through the NVIDIA device plugin
and its MIG strategy. MIG availability depends on the specific GPU model
and configuration.

  -----------------------------------------------------------------------
  Framework               GPU resource            MIG / sharing notes
                          integration
  ----------------------- ----------------------- -----------------------
  KServe                  Predictor containers    MIG resources can be
                          can request GPU         exposed by
                          resources through       Kubernetes/NVIDIA
                          Kubernetes resource     device-plugin
                          requests and limits.    configuration and
                          The actual runtime and  requested as
                          image must support the  schedulable resources
                          selected GPU backend.   where supported. KServe
                                                  does not create MIG
                                                  partitions; the GPU and
                                                  node configuration must
                                                  provide them.

  Ray Serve               Each Serve replica can  Fractional Ray
                          reserve GPU resources   reservations are
                          using                   scheduler accounting,
                          `ray_actor_options`,    not equivalent to MIG
                          including `num_gpus`.   hardware isolation. MIG
                          Ray supports fractional devices can be
                          logical GPU             represented to the Ray
                          reservations, such as   cluster as available
                          `0.5`, to schedule      GPU resources when
                          multiple replicas       Kubernetes exposes them
                          against one GPU's       correctly.
                          logical capacity.

  BentoML                 BentoML services can    Actual sharing and MIG
                          declare GPU resource    partitioning are
                          requirements. On        determined by the GPU
                          Kubernetes, the         platform, device
                          container and pod must  plugin, and deployment
                          receive the             configuration. BentoML
                          corresponding GPU       service configuration
                          resources and use a     alone does not
                          compatible ML runtime.  partition a physical
                                                  GPU.
  -----------------------------------------------------------------------

**Operational trade-offs**

-   GPU requests should be explicit and consistent with the model
    runtime's actual device usage.
-   GPU utilization, memory pressure, and model concurrency must be
    monitored; allocating a GPU does not guarantee efficient
    utilization.
-   MIG can provide hardware-level partitioning and stronger isolation
    between workloads, but reduces the flexibility of the available
    partition sizes and requires supported hardware.
-   Time-slicing or fractional logical allocation can improve
    utilization for small models, but does not provide the same memory
    and fault isolation as MIG.
-   A production comparison should measure throughput, tail latency, GPU
    memory, utilization, and isolation under concurrent workloads.

**What this project validated:** None of the three deployments used an
NVIDIA GPU. The host was an Apple Silicon Mac, so GPU sharing and MIG
were not experimentally evaluated.

### 11.3 Cold-Start Behaviour

A cold start is the time required for a serving system to become able to
handle inference after it has been inactive or newly created. It can
include several different stages:

1.  Scheduling the workload.
2.  Pulling the container image, if it is not cached.
3.  Starting the container and runtime.
4.  Loading model artifacts and initializing dependencies.
5.  Passing readiness checks.
6.  Successfully completing the first inference request.

These stages should not be conflated. Pod readiness is not necessarily
the same as end-to-end inference readiness.

  -----------------------------------------------------------------------
  Framework               Main sources of startup Relevant considerations
                          delay
  ----------------------- ----------------------- -----------------------
  KServe                  Kubernetes scheduling,  Model caching, image
                          model storage access,   caching, storage
                          predictor container     latency, runtime
                          startup, runtime        choice, and minimum
                          initialization, and     replicas influence
                          model loading. In       startup behaviour.
                          serverless mode,
                          scale-from-zero adds
                          activation and
                          routing/wake-up
                          overhead.

  Ray Serve               Ray cluster/head        Distinguish Serve
                          availability, worker    replica startup from
                          scheduling, replica     KubeRay worker-node
                          actor creation,         startup. Keeping a warm
                          application             replica or warm cluster
                          initialization, and     reduces activation
                          model loading. If the   delay but consumes
                          Ray cluster itself must resources.
                          grow, worker Pod
                          provisioning adds
                          another stage.

  BentoML                 Kubernetes Pod          Image size, dependency
                          scheduling, image       footprint, model
                          availability, Bento     loading strategy,
                          service process         readiness
                          startup, dependency     configuration, and
                          initialization, and     minimum replicas
                          model loading. Managed  influence startup time.
                          scale-to-zero adds
                          queueing and service
                          wake-up behaviour.
  -----------------------------------------------------------------------

**Measurements from this project**

  Framework      Recorded time What was measured
  ----------- ---------------- ----------------------------------------------
  KServe        13.842 seconds Replacement predictor Pod became Ready
  Ray Serve         39 seconds Replacement Ray head Pod became Ready
  BentoML           14 seconds Replacement BentoML serving Pod became Ready

All images were already cached locally. The measurements do not include
a fresh image pull. The Ray measurement is for the Ray head Pod, while
the other measurements are for serving Pods.

**Interpretation:** These are cached-image Pod replacement-to-readiness
measurements. They are not scale-to-zero measurements, do not include
the full first-inference path, and are not strictly equivalent across
frameworks. The project did not measure time from an idle scale-to-zero
state through to a successful prediction.

### 11.4 Canary Deployment

A canary deployment releases a new model version to a small portion of
production traffic while the existing version continues serving the
majority. Operators compare error rates, latency, and model-specific
quality signals before increasing the new version's traffic share or
rolling back.

  -----------------------------------------------------------------------
  Framework               Documented approach     Important limitation /
                                                  dependency
  ----------------------- ----------------------- -----------------------
  KServe                  Supports canary rollout KServe's documented
                          and traffic percentage  serverless canary
                          configuration for       rollout depends on
                          supported deployment    serverless deployment
                          modes. The new revision mode and its
                          can receive a           networking/Knative
                          controlled percentage   components. Support
                          while the previous      differs by deployment
                          healthy revision serves mode and release.
                          the remainder.

  Ray Serve               Supports multiple       Traffic-splitting logic
                          deployments and         and experiment analysis
                          application routing     need to be designed and
                          patterns. A/B or canary operated by the
                          routing can be          application or routing
                          implemented in an       layer; do not assume a
                          ingress/router layer,   single built-in
                          for example by          percentage-based
                          selecting a deployment  rollout feature
                          based on a stable user  identical to KServe's.
                          key or experiment
                          assignment.

  BentoML                 BentoCloud documents    The cited canary
                          canary deployments with workflow is a
                          percentage-based        BentoCloud managed
                          traffic distribution    deployment feature. It
                          and routing by random   should not be
                          selection or stable     represented as a
                          header/query values.    feature demonstrated by
                                                  this project's plain
                                                  Kubernetes Deployment
                                                  and Service manifests.
  -----------------------------------------------------------------------

**Recommended canary process**

1.  Deploy the new model version alongside the stable version.
2.  Validate health and schema compatibility before routing production
    traffic.
3.  Send a small percentage (for example, 5--10%) to the candidate
    version.
4.  Compare error rate, latency, resource use, and relevant
    model-quality indicators.
5.  Increase traffic in controlled steps if results are acceptable.
6.  Roll back to the stable version if the candidate fails its release
    criteria.

**What this project validated:** No second model version or canary
traffic split was deployed. Canary behaviour is covered here as research
only.

### 11.5 A/B Testing

A/B testing compares two or more model versions using traffic assigned
to distinct variants. The purpose is to determine whether one version
performs better against defined evaluation criteria. Unlike a canary
rollout, which primarily reduces deployment risk, an A/B test is an
experiment intended to compare outcomes.

  -----------------------------------------------------------------------
  Framework               How A/B testing can be  Considerations
                          implemented
  ----------------------- ----------------------- -----------------------
  KServe                  Deploy separate model   Use stable assignment,
                          versions or predictors  preserve experiment
                          and route requests      identifiers, log
                          through supported       model/version served,
                          traffic-management      and analyze outcomes.
                          facilities or an
                          external gateway.
                          KServe's canary traffic
                          split can provide
                          controlled exposure,
                          but a traffic split
                          alone is not a complete
                          statistical A/B
                          experiment.

  Ray Serve               Implement a             Ensure assignment
                          router/ingress          remains stable for the
                          deployment that assigns experiment unit and
                          requests to separate    collect per-variant
                          model deployments, for  metrics.
                          example by hashing a
                          user or request
                          identifier.

  BentoML                 Deploy multiple         Distinguish managed
                          service/model versions  BentoCloud traffic
                          and use a routing layer routing from a
                          or BentoCloud's         self-managed Kubernetes
                          documented              setup.
                          version-routing options
                          to assign traffic.
  -----------------------------------------------------------------------

**A/B testing requirements**

-   Define the hypothesis and primary success metric before starting.
-   Assign users or requests consistently to variants to avoid
    contamination.
-   Log the experiment ID, assigned variant, model version, timestamp,
    and outcome.
-   Compare quality and operational metrics, not only request latency.
-   Use an adequate sample size and account for statistical uncertainty.
-   Keep a rollback path if a variant causes reliability or safety
    regressions.

**Canary versus A/B:** Canary release is primarily a progressive
delivery and risk-control technique. A/B testing is an experimental
design for comparing outcomes. A canary traffic split may be used to
expose a candidate model, but it does not by itself establish a valid
A/B test.

**What this project validated:** No A/B experiment, variant assignment,
or per-variant outcome analysis was performed.

### 11.6 Payload and Response Schemas

A model-serving API contract defines the request fields, data types,
tensor shape, response fields, and error behaviour. A consistent
contract makes clients portable across serving systems and prevents
silent incompatibilities.

This project used the same custom JSON contract for all three
implementations:

**Request**

``` json
{
  "instances": [
    [17.99, 10.38, 122.8, 1001, 0.1184, 0.2776, 0.3001, 0.1471, 0.2419, 0.07871, 1.095, 0.9053, 8.589, 153.4, 0.006399, 0.04904, 0.05373, 0.01587, 0.03003, 0.006193, 25.38, 17.33, 184.6, 2019, 0.1622, 0.6656, 0.7119, 0.2654, 0.4601, 0.1189]
  ]
}
```

**Response**

``` json
{
  "predictions": [0]
}
```

The request contains one instance with 30 numeric features. The response
contains one predicted class. The project verified HTTP 200 and the
expected response for this test input.

  -----------------------------------------------------------------------
  Framework               API/schema approach     Project implementation
  ----------------------- ----------------------- -----------------------
  KServe                  Provides versioned      The deployed
                          inference protocol      scikit-learn runtime
                          options, including the  was exercised using the
                          KServe V1               project's `instances`
                          `instances`/`inputs`    request and prediction
                          style and the           response.
                          standardized V2 tensor
                          protocol.

  Ray Serve               Exposes HTTP endpoints  The custom Serve
                          through Serve;          application exposed the
                          applications can use    common prediction route
                          raw Starlette requests  and accepted the shared
                          or FastAPI integration  JSON body.
                          for typed validation
                          and generated API
                          schemas.

  BentoML                 Service APIs declare    The custom BentoML
                          input/output types      service exposed the
                          using Python types,     common prediction route
                          Pydantic types, and     and accepted the shared
                          other supported IO      JSON body.
                          types; validation is
                          performed against the
                          declared schema.
  -----------------------------------------------------------------------

**Important compatibility note:** A common payload implemented by these
three applications does not mean all three are using the same native
protocol internally. KServe's V2 protocol uses a tensor-oriented
`inputs` structure with fields such as `name`, `shape`, `datatype`, and
`data`. The project's tested `instances`/`predictions` structure is the
common application contract used for this comparison.

**Recommended production schema practices**

-   Validate that each input instance contains exactly 30 numeric
    values.
-   Reject missing, extra, non-numeric, or malformed features with a
    clear client error.
-   Document feature order and preprocessing expectations.
-   Return a stable response structure and meaningful HTTP error
    responses.
-   Version the API contract when making incompatible changes.
-   Include model/version identifiers in production logs and, where
    appropriate, responses.

## 12. Research Comparison Summary

  ----------------------------------------------------------------------------
  Topic             KServe               Ray Serve         BentoML
  ----------------- -------------------- ----------------- -------------------
  Autoscaling       Kubernetes/KServe    Serve replica     BentoCloud
                    autoscaling;         autoscaling;      autoscaling;
                    mode-dependent       KubeRay worker    Kubernetes-native
                    metrics and          Pod autoscaling   autoscaling can be
                    controllers          is a separate     configured for
                                         layer             self-managed
                                                           deployments

  Scale-to-zero     Supported in         Serve supports    Documented in
                    serverless/Knative   zero minimum      BentoCloud with
                    configuration with   replicas; cluster minimum replicas
                    minimum replicas set and worker        set to zero
                    to zero              lifecycle must
                                         also be
                                         considered

  GPU allocation    Kubernetes GPU       Per-replica GPU   Service GPU
                    resource requests    reservations      resource
                    and compatible       through Ray actor declarations and
                    runtime              options;          Kubernetes GPU
                                         fractional        allocation
                                         logical
                                         reservations
                                         supported

  NVIDIA MIG        Relies on            Can schedule      Relies on
                    NVIDIA/Kubernetes    resources exposed Kubernetes/NVIDIA
                    device-plugin        to Ray by         device-plugin
                    exposure of MIG      Kubernetes;       configuration;
                    resources            fractional GPU    BentoML does not
                                         reservation is    create MIG
                                         not MIG           partitions

  Canary            Built-in canary      Implement through BentoCloud managed
                    rollout in supported application       canary traffic
                    deployment modes     routing / ingress routing
                                         logic

  A/B testing       Can be assembled     Custom router can Multiple versions
                    with versioned       assign traffic to and routing;
                    predictors and       model deployments experiment design
                    traffic routing;                       and analysis remain
                    experiment analysis                    necessary
                    is external

  API schema        KServe V1/V2         HTTP/Starlette or Typed service IO
                    protocols and        FastAPI-based     with
                    runtime-specific     application       Python/Pydantic
                    APIs                 schemas           schemas
  ----------------------------------------------------------------------------

This table describes documented capabilities and integration patterns,
not a feature test performed in this project. Exact availability depends
on framework version, deployment mode, Kubernetes configuration, and
whether a managed product is being used.

## 13. References

The following official documentation was consulted for the research
comparison. Documentation pages may describe newer releases than the
versions used in this local experiment; version-specific behaviour
should be checked before applying configurations to a production
cluster.

### KServe

-   [KServe deployment modes and installation
    requirements](https://kserve.github.io/website/docs/developer-guide)
-   [KServe autoscaling with Knative Pod
    Autoscaler](https://kserve.github.io/website/docs/model-serving/predictive-inference/autoscaling/kpa-autoscaler)
-   [KServe canary rollout
    strategy](https://kserve.github.io/website/docs/model-serving/predictive-inference/rollout-strategies/canary)
-   [KServe control-plane API
    reference](https://kserve.github.io/website/docs/reference/crd-api)
-   [KServe V1 inference
    protocol](https://kserve.github.io/website/docs/concepts/architecture/data-plane/v1-protocol)
-   [KServe V2 inference
    protocol](https://kserve.github.io/website/docs/concepts/architecture/data-plane/v2-protocol)
-   [KServe GPU and multi-GPU inference
    documentation](https://kserve.github.io/website/docs/next/model-serving/generative-inference/multi-node)

### Ray Serve / KubeRay

-   [Ray Serve
    autoscaling](https://docs.ray.io/en/latest/serve/autoscaling-guide.html)
-   [KubeRay
    autoscaling](https://docs.ray.io/en/latest/cluster/kubernetes/user-guides/configuring-autoscaling.html)
-   [Ray Serve resource allocation and GPU
    reservations](https://docs.ray.io/en/latest/serve/resource-allocation.html)
-   [Ray Serve HTTP and FastAPI
    integration](https://docs.ray.io/en/latest/serve/http-guide.html)
-   [Ray Serve production deployment on
    Kubernetes](https://docs.ray.io/en/latest/serve/production-guide/kubernetes.html)

### BentoML

-   [BentoML input and output
    types](https://docs.bentoml.com/en/latest/build-with-bentoml/iotypes.html)
-   [BentoML GPU
    inference](https://docs.bentoml.com/en/latest/build-with-bentoml/gpu-inference.html)
-   [BentoCloud autoscaling and
    scale-to-zero](https://docs.bentoml.com/en/bentocloud/scale-with-bentocloud/scaling/autoscaling.html)
-   [BentoCloud canary
    deployments](https://docs.bentoml.com/en/latest/scale-with-bentocloud/deployment/canary-deployments.html)
