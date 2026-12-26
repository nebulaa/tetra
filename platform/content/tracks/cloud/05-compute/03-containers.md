---
title: Container isolation
level: advanced
needs: [compute.ec2-imds]
summary: |
  A container is a process on a shared host, kept apart by settings that can be loosened. Security
  comes in layers: what is in the image and where it came from, how the container is started, and
  which AWS permissions it gets. Containers should run without root or privileged mode, from small
  images that are rebuilt often, and each workload should have its own role instead of the host's.
  This topic covers containers on ECS and EKS alike. The next one covers Kubernetes itself.
sheets: [Docker_Security_Cheat_Sheet.md]
resources:
  - {title: "Amazon EKS best practices guide for security", url: "https://docs.aws.amazon.com/eks/latest/best-practices/security.html", type: doc, source: AWS}
  - {title: "Amazon ECS task IAM role", url: "https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html", type: doc, source: AWS}
  - {title: "Docker Security Cheat Sheet", url: "https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html", type: doc, source: OWASP}
opener: >-
  An attacker finds a bug that lets them run commands inside one of your containers. Is the machine underneath
  safe? What does it depend on?
ideas:
  - id: shared-kernel
    title: What a container really is
    idea: >-
      A process on a shared machine, fenced off by the operating system. There is one kernel for everybody, so
      the fence is only as strong as the settings and the kernel.
  - id: settings-open-the-fence
    title: What opens the fence
    idea: >-
      Privileged mode, folders of the host mounted inside, and the container runtime's socket. Each hands the
      host to whoever is in the container.
  - id: drop-what-is-not-needed
    title: How to start one safely
    idea: >-
      A user without root, no extra capabilities, no way to gain privileges, and a read-only file system. Most
      applications never notice.
  - id: image-is-the-server
    title: What the image decides
    idea: >-
      Everything in it is yours to patch. Start from a small base, pin what you build from, scan it, and rebuild
      often, because an image goes stale while it just sits there.
  - id: own-role-not-the-hosts
    title: Which AWS permissions a container gets
    idea: >-
      Its own, through a task role or a pod's role. If it can reach the host's metadata service it can also take
      the host's role, so block that.
checks:
  - q: Why should pods not use the node's instance role?
    a: Every pod on the node would share the node's permissions. Per-pod roles through Pod Identity or IRSA scope access to each workload.
  - q: What does running a container as privileged allow?
    a: Near-complete access to the host's devices and kernel capabilities, which makes escaping to the node straightforward.
boss:
  questions:
    - ideas: [image-is-the-server, drop-what-is-not-needed]
      q: What are the layers of container security, from image to runtime?
      rubric:
        - Image contents and supply chain, such as minimal base images, vulnerability scanning and trusted registries
        - Runtime configuration, such as non-root user, no privileged mode, dropped capabilities and read-only filesystem
        - Orchestrator access control, such as Kubernetes RBAC and admission policies
        - Workload identity and network segmentation between workloads
      followups:
        - Which of those would have the most effect against a container escape?
    - ideas: [own-role-not-the-hosts]
      q: How does a pod in EKS get AWS credentials, and what is the secure way to set that up?
      rubric:
        - Through EKS Pod Identity or IAM roles for service accounts, which map a Kubernetes service account to an IAM role
        - The role is scoped to what that workload needs
        - Block pod access to the node's instance metadata so pods cannot use the node role
        - The trust policy is restricted to the specific cluster, namespace and service account
      followups:
        - What goes wrong if the trust policy does not check the service account name?
    - ideas: [shared-kernel, settings-open-the-fence, drop-what-is-not-needed]
      q: >-
        A developer says a container is like a small virtual machine, so a break-in stays inside it. Where is that wrong, and
        which settings decide how wrong it is?
      rubric:
        - Containers share the host's kernel, so a kernel flaw or a loose setting leads to the host
        - Privileged mode, host mounts and the container runtime's socket hand over the host more or less directly
        - Running without root, dropping capabilities and forbidding extra privileges make an escape much harder
        - Where strong separation is needed, use separate hosts or a runtime that gives each workload its own small virtual machine
      followups:
        - Two customers' code must run on the same platform. Are containers enough?
    - ideas: [settings-open-the-fence, shared-kernel]
      q: >-
        A build tool runs in a container and needs to build other containers. The team mounts the host's Docker socket into it
        and says it is not privileged, so it is fine. What is wrong, and what do you offer?
      rubric:
        - Whoever can talk to the socket can start any container on the host, including a privileged one that mounts the host's disk
        - So access to the socket is the same as administrator rights on the host
        - Use a builder that needs no daemon or runs without root, or a build service
        - If it cannot be avoided for now, give builds their own throwaway hosts with nothing of value on them
      followups:
        - Who can put code into those builds?
    - ideas: [own-role-not-the-hosts, settings-open-the-fence]
      q: >-
        On an ECS cluster running on EC2, a small reporting container can read a bucket that its task role does not mention.
        How is that possible, and how do you fix it?
      rubric:
        - The container reached the host's metadata service and used the instance's role
        - Every task on that host can do the same, whatever its own role says
        - Block access to the metadata service from containers, and give each task its own role
        - Cut the instance role down to what the host needs, or use Fargate where there is no shared host of yours
      followups:
        - What is the difference between the task role and the task execution role?
    - move: spot
      ideas: [image-is-the-server, drop-what-is-not-needed]
      q: >-
        This Dockerfile builds the image for the booking API. Mark what makes the image less safe to ship and run.
      exhibit:
        title: Dockerfile
        language: dockerfile
        text: |
          FROM python:latest
          WORKDIR /app
          COPY requirements.txt .
          RUN pip install --no-cache-dir --require-hashes -r requirements.txt
          ARG NPM_TOKEN=npm-demo-9f31
          COPY src/ ./src/
          COPY gunicorn.conf.py .
          ENV PYTHONUNBUFFERED=1
          EXPOSE 8000
          USER root
          CMD ["gunicorn", "-c", "gunicorn.conf.py", "src.api:app"]
      problems:
        - find: 'FROM python:latest'
          why: >-
            This tag points at something new every so often, so you cannot say what you shipped. It is also a large image with
            many tools the API never uses. Pin a small one by version and digest.
        - find: 'ARG NPM_TOKEN=npm-demo-9f31'
          why: >-
            Build arguments stay visible in the image's history. Anyone who can pull the image can read the token. Use a build
            secret, and replace this token.
        - find: 'USER root'
          why: >-
            The API runs as root for no reason, which makes escaping to the host easier. Create a normal user and switch to it.
---
## What a container is

A container looks like its own machine. It is a group of processes on a shared host, and the operating system limits what they can see and use.

| | Virtual machine | Container |
|---|---|---|
| Kernel | Its own | Shared with the host and every other container |
| What keeps it apart | The hypervisor | Kernel features and settings |
| Starts in | Seconds to minutes | Under a second |

So an attacker inside a container has two ways out: a flaw in the kernel, or a setting that opens the door. The second is far more common.

## Settings that open the door

- **Privileged mode** switches off most of the separation. The container can use the host's devices, and getting to the host is easy.
- **Host folders** mounted inside. If `/` or `/etc` of the host can be written, the host is lost.
- **The runtime socket**, such as `/var/run/docker.sock`. Whoever can talk to it can start a privileged container. Build tools ask for it often.
- **Sharing the host's network or process list.** The container can reach local services and see other processes.

Refuse these by policy, and treat every exception as administrator access to the host.

## Settings that hold it shut

| Setting | Why |
|---|---|
| Run as a normal user | Root inside is much closer to root outside |
| Drop all capabilities, add back the one you need | Takes away powers that most applications never use |
| No new privileges | Helper programs cannot raise their rights |
| Read-only file system, with one folder for scratch files | An attacker cannot drop tools or change the application |
| Memory and CPU limits | One container cannot starve the others |

Most web applications run with all of these and no changes to the code.

If you must run code from people who do not trust each other, a plain container is not enough. Use separate hosts, or a runtime that gives each workload its own small virtual machine. Fargate gives each task its own.

## The image

The image is the operating system you ship, and nobody patches it for you.

- **Start small.** A minimal or distroless base has fewer flaws and no shell for an attacker to use.
- **Pin it.** `latest` changes under you. A digest names exactly one image.
- **Keep build tools out.** Use a multi-stage build and copy only the result.
- **No secrets.** Every layer can be read by anyone who can pull the image. Deleting a file in a later layer does not remove it from the earlier one, and build arguments show up in the history.
- **Scan and rebuild.** Scan in the pipeline and in the registry. Rebuild on a schedule, because an image that has not changed still collects known flaws.
- **Know where it came from.** Run only images from your own registry. Signing is covered in the DevSecOps track.

## Which AWS permissions it gets

Give each workload its own role.

| Platform | How |
|---|---|
| ECS | **Task role**, for your application |
| EKS | **Pod Identity**, or IAM roles for service accounts (IRSA) |

ECS has a second role that is easy to mix up. The **task execution role** belongs to the platform, which uses it to pull the image and write logs before your code runs. Do not give application permissions to it.

Then close the back door. On EC2 hosts, a container may be able to reach the **host's** metadata service and take the host's role. If so, every container on that host has those permissions, whatever its own role says.

- Require IMDSv2 and leave the hop limit at 1. The token's answer then does not reach containers on their own network.
- On ECS, the agent has a setting that blocks it for tasks with their own network interface.
- Containers that share the host's network can still reach it, so avoid those.
- Keep the host's role as small as you can.

## If one is compromised

Containers are meant to be thrown away, which helps you recover and hurts your investigation. Before you replace it:

1. Isolate it: stop new traffic and block its way out.
2. Save what will vanish: logs, running processes, changed files, memory if you can.
3. Find out what its role did, in CloudTrail.
4. Replace it from an image where the flaw is fixed. Restarting the same image brings the same hole back.

## In a review

1. Which containers are privileged, mount host folders or hold the runtime socket, and why?
2. Which run as root?
3. Can a container reach the host's credentials? Try it.
4. How old is the oldest image in production?
