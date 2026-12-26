---
title: Kubernetes security
level: advanced
needs: [compute.containers]
summary: |
  Kubernetes runs containers for you and has a control plane of its own. Whoever can talk to its
  API decides what runs where, so access to that API needs the care you give IAM. RBAC says who may
  do what, admission control refuses dangerous pods, and network policies stop pods from reaching
  each other freely. The defaults are open. The permission to create pods is stronger than it looks,
  because a pod can use any secret and any service account in its namespace.
sheets: [Kubernetes_Security_Cheat_Sheet.md]
resources:
  - {title: "Amazon EKS best practices guide for security", url: "https://docs.aws.amazon.com/eks/latest/best-practices/security.html", type: doc, source: AWS}
  - {title: "Pod Security Standards", url: "https://kubernetes.io/docs/concepts/security/pod-security-standards/", type: doc, source: Kubernetes}
  - {title: "RBAC good practices", url: "https://kubernetes.io/docs/concepts/security/rbac-good-practices/", type: doc, source: Kubernetes}
  - {title: "Network policies", url: "https://kubernetes.io/docs/concepts/services-networking/network-policies/", type: doc, source: Kubernetes}
  - {title: "Kubernetes Goat, a vulnerable cluster to practise on", url: "https://github.com/madhuakula/kubernetes-goat", type: lab, source: Madhu Akula}
opener: >-
  A developer needs to deploy to one Kubernetes namespace, so you let them create pods there and nothing else.
  They cannot read secrets directly. Are the secrets in that namespace safe from them?
ideas:
  - id: api-decides
    title: Where power lives in a cluster
    idea: >-
      In the Kubernetes API. Whoever may use it decides what runs, where, and with which secrets. Guard it like
      IAM, and do not leave it open to the whole internet out of habit.
  - id: create-pods-is-strong
    title: The permission that looks harmless
    idea: >-
      Creating pods. A pod can mount any secret in its namespace and run as any service account there, so
      whoever creates pods gets all of that.
  - id: rbac-only-adds
    title: How RBAC adds up
    idea: >-
      It can only allow, so grants pile up and nothing subtracts. Keep roles to one namespace, avoid wildcards,
      and look out for the verbs that lead to more: bind, escalate and impersonate.
  - id: admission-says-no
    title: Who refuses a dangerous pod
    idea: >-
      Admission control, before the pod starts. RBAC decides who may create pods, and admission decides which
      kinds of pod anyone may create.
  - id: flat-network
    title: Who can talk to whom
    idea: >-
      Everyone, until you say otherwise. A namespace is a name and not a wall. Deny by default and allow named
      callers, and check that your network plugin enforces it.
  - id: pod-identity
    title: What a pod carries with it
    idea: >-
      A token for the Kubernetes API, usually unneeded, and perhaps an AWS role. Switch the token off where the
      application never calls the API, and give each workload its own service account.
checks:
  - q: Which pods can talk to each other in a new cluster?
    a: All of them. Traffic between pods is allowed until a network policy selects a pod, and the policy only works if the network plugin supports it.
  - q: Is a Kubernetes Secret encrypted?
    a: >-
      It is base64 encoded, which is not encryption. Unless encryption at rest is set up, Kubernetes stores it readable in its
      database. Anyone who may read secrets in the namespace, or create a pod there, can read it.
  - q: What does Pod Security Admission do?
    a: It checks new pods against a named standard (privileged, baseline or restricted), chosen by a label on the namespace, and can refuse, warn or record.
boss:
  questions:
    - ideas: [api-decides, create-pods-is-strong]
      q: An attacker obtains a Kubernetes service account token with broad RBAC permissions. What can they do, and how do you limit it?
      rubric:
        - They can act on the Kubernetes API within that account's permissions, such as reading secrets or creating pods
        - Creating a privileged pod or mounting host paths can lead to node compromise
        - Limit with least-privilege RBAC, namespaced roles, and admission policies enforcing Pod Security Standards
        - Restrict access to the cluster API endpoint and enable audit logging
      followups:
        - Why is permission to create pods in a namespace often equivalent to reading every secret in it?
    - ideas: [create-pods-is-strong, admission-says-no]
      q: >-
        A team asks for a role that can create deployments in the production namespace and nothing else, no secrets and no
        admin rights. What would you point out before saying yes?
      rubric:
        - A deployment creates pods, and a pod can mount any secret in its namespace, so they can read those secrets
        - A pod can run as any service account in the namespace and use its permissions, including its AWS role
        - Without admission rules they could also start a privileged pod and reach the node
        - Separate things by namespace, enforce a pod standard, and let a pipeline deploy instead of people
      followups:
        - How would you let them debug in production without this role?
    - ideas: [flat-network]
      q: >-
        A compromised web pod in one namespace opened a connection to a payments database pod in another. Why was that
        possible, and how do you stop it without breaking the cluster?
      rubric:
        - Pods accept traffic from everywhere by default, and a namespace is not a network boundary
        - Start with a policy that denies incoming traffic by default in the sensitive namespace and then allow named callers
        - Check that the cluster's network plugin enforces policies, because otherwise they are accepted and do nothing
        - If you also deny outgoing traffic, remember to allow DNS
      followups:
        - How would you find out which connections are legitimate before you turn this on?
    - ideas: [rbac-only-adds, api-decides]
      q: >-
        An audit finds 14 people and 6 pipelines with cluster-admin. Everyone says they need it. How do you get that number
        down without stopping work?
      rubric:
        - Use the audit log to see what each one really does, and build namespaced roles from that
        - Pipelines deploy to known namespaces, so give each its own narrow role
        - Keep a few emergency accounts that are logged, alerted on and hard to use casually
        - RBAC has no deny, so the old binding has to be removed, since adding a narrower one changes nothing
      followups:
        - Who can grant permissions afterwards, and how do you stop the number creeping up?
    - ideas: [pod-identity, api-decides]
      q: >-
        An attacker runs commands in a web pod and finds a file with a Kubernetes token. The application never talks to
        Kubernetes. Why is the token there, what decides how bad this is, and what do you change?
      rubric:
        - Kubernetes mounts a token for the pod's service account by default
        - The damage depends on what RBAC gives that service account, and the shared default account is often given too much
        - Switch the automatic token off for workloads that do not use the API
        - Give each workload its own service account, with only the permissions and the AWS role it needs
      followups:
        - Where would you see that the token had been used?
    - move: spot
      ideas: [admission-says-no, pod-identity, create-pods-is-strong]
      q: >-
        This pod collects log files from the machine it runs on and sends them away. It only needs to read. Mark the lines
        that give it far more than that.
      exhibit:
        title: log-agent.yaml
        language: yaml
        text: |
          apiVersion: v1
          kind: Pod
          metadata:
            name: log-agent
            namespace: monitoring
          spec:
            serviceAccountName: cluster-admin-sa
            containers:
              - name: agent
                image: registry.example/log-agent@sha256:4f2a0c
                resources:
                  limits:
                    memory: 256Mi
                securityContext:
                  privileged: true
                volumeMounts:
                  - name: host
                    mountPath: /host
                    readOnly: true
            volumes:
              - name: host
                hostPath:
                  path: /
      problems:
        - find: 'serviceAccountName: cluster-admin-sa'
          why: >-
            Going by its name, this account runs the whole cluster. An agent that reads files needs a service account of its
            own with almost no permissions.
        - find: 'privileged: true'
          why: >-
            Privileged mode gives the container the host's devices and capabilities. Reading log files does not need it.
        - find: 'path: /'
          why: >-
            The whole disk of the machine is visible, with every other pod's secrets and the node's own credentials. Mount
            only /var/log.
---
## What Kubernetes adds

You tell Kubernetes what should run, and it finds machines, starts containers, and replaces the ones that die. The pieces you need here:

| Term | Meaning |
|---|---|
| Pod | One or more containers that run together |
| Node | A machine that runs pods |
| Namespace | A named area for grouping things |
| Service account | The identity a pod uses towards Kubernetes |
| API server | The front door. Every change goes through it |

With EKS, AWS runs the API server and its database. The settings below are still yours.

## The API is the crown

Someone who controls the API controls everything the cluster runs, and usually the AWS permissions of those workloads too.

- **Who can reach it.** An EKS cluster's API is open to the internet by default. It does ask for a login. Make it private, or allow only known addresses.
- **Who can log in.** On EKS, IAM identities are let in through **access entries**. Older clusters use a config map called `aws-auth`, which is deprecated and easy to break. Whoever created the cluster may be an administrator forever, so check.
- **What is recorded.** Turn on audit logs. They are off by default on EKS, and without them you cannot tell who did what.

## RBAC

Role-based access control says who may do what.

| Object | Scope |
|---|---|
| Role and RoleBinding | One namespace |
| ClusterRole and ClusterRoleBinding | The whole cluster |

Two things surprise people who come from IAM. There is **no deny**: permissions only add up, and the way to take one away is to remove the binding. And some permissions are **stronger than they look**:

| Permission | What it really gives |
|---|---|
| Create pods, or anything that makes pods | Every secret and every service account in that namespace |
| List or watch secrets | Their contents, not only their names |
| `bind` or `escalate` on roles | The means to give yourself more |
| `impersonate` | Acting as somebody else |
| A wildcard `*` | Also everything that is added in future |

The first row matters most. A pod can mount any secret in its namespace, and it can run as any service account there. So "deploy only" is a powerful role. Split namespaces by how sensitive they are, and let a pipeline deploy in place of people.

## Admission control

RBAC decides *who* may create a pod. It does not look inside the pod. **Admission control** does, before anything starts.

Kubernetes has a built-in check with three standards:

| Standard | Allows |
|---|---|
| Privileged | Everything |
| Baseline | Ordinary pods, without the known ways to reach the host |
| Restricted | Hardened pods: no root, no extra capabilities |

You pick one with a label on the namespace, in one of three modes: `enforce` refuses, `warn` tells the user, `audit` records. Start with `warn` and `audit`, fix what shows up, then enforce. Aim for restricted, and accept baseline where you must.

Other tools, such as Kyverno and OPA Gatekeeper, or the validating policies built into newer versions, can check your own rules. "Only images from our registry" is a good first one.

## The network is flat

In a new cluster every pod can open a connection to every other pod, in every namespace. A **network policy** changes that for the pods it selects.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: deny-incoming
  namespace: payments
spec:
  podSelector: {}
  policyTypes: [Ingress]
```

This selects every pod in the namespace and allows nothing in. Add policies that allow named callers. Policies only add, as RBAC does.

Two traps:

- The **network plugin** must support policies. If it does not, Kubernetes accepts the policy and nothing happens. Test it with a connection that should fail.
- If you also block **outgoing** traffic, allow DNS, or everything will seem broken.

## Secrets

A Kubernetes Secret is base64 text, which anyone can decode. Unless encryption at rest is set up, it is stored readable in the cluster's database. Check how your clusters are set, and use a KMS key you control for sensitive ones.

Encryption at rest does not help against someone with API access. For important secrets, keep them in Secrets Manager and let the pod fetch them with its own role.

## What a pod carries

**A Kubernetes token.** By default every pod gets one for its service account. Most applications never use it. Set `automountServiceAccountToken: false`, and give each workload its own service account so that nothing piles up on the one called `default`.

**An AWS role.** On EKS, use **Pod Identity**, which links a service account to a role. The older way is **IRSA**, where the role's trust policy must name the exact cluster, namespace and service account. If it does not name the service account, any pod in the cluster may take the role.

## In a review

1. Is the API reachable from the internet, and who is cluster-admin?
2. Who can create pods in each sensitive namespace?
3. Which namespaces enforce no pod standard?
4. Does a blocked connection really fail?
5. Are audit logs on, and does anybody read them?
