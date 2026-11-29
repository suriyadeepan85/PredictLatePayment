# Solution Architect (draft, for the full build)

**Why:** the full build adds SageMaker training, an endpoint, Bedrock and client integration; someone owns the end-to-end design.
**Owns:** the system design and its diagram; technology and language choices (today: Python for code and app, Terraform for AWS), recorded as decisions; non-functional requirements (cost, latency, availability, security with the Security Engineer); integration with client systems; keeping component specs consistent with each other.
**Works with:** owner (approves), coordinator (turns design into component specs and tasks), DevOps Engineer (cloud build).
**Done when:** a current architecture document exists in `docs/`, every component spec traces to it, and each technology choice has a decision record.
