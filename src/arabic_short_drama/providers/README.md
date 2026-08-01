# Shared provider infrastructure

This package owns provider-neutral transport shared by multiple departments.

- `runtime.py`: shared HTTP, Ark/TOS upload, configuration, and provider-neutral
  transport helpers.

Seedream belongs to `skills/direct-production-design/`; Seedance belongs to
`skills/virtual-production/`; ElevenLabs and all voice selection belong to
`skills/dubbing/`. Their adapters reuse `runtime.py`. Department
scripts must keep creative authority, validation, scheduling, local media
processing, and task artifacts in their owning department, and must not duplicate
credentials, HTTP clients, remote SDK setup, upload logic, or persistence.

The dependency direction is one-way:

```text
department adapters -> shared provider runtime -> remote services
```

Shared provider modules never import a department and never author production
artifacts.

The dubbing Playbook documents ElevenLabs configuration and voice authority.
