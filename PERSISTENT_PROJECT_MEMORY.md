# Owner operations

Use the installed CLI in the workspace. List is budget limited. Export emits all notes locally. Do not paste private exports into an agent.

    cortex memory list
    cortex memory inspect ID
    cortex memory export
    cortex memory forget ID

For safe quoting in PowerShell use Python from the installed venv. Run in a trusted local shell only.

    from cortex import Runtime
    owner = Runtime(".", "codex", owner=True)
    note = dict(kind="decision", source="project owner", scope="format",
                text="Use sorted JSON", dependencies=["policy.py"])
    print(owner.manage("approve", **note))

This grants one exact cortex_memory_write call from the codex label for five minutes at that revision. Ask the agent to use those fields verbatim. Alternatively owner.memory_write(**note) immediately records the note. To correct, pass replaces with the earlier ID. CLI memory add and approve accept one JSON object, with --agent for the client label. Inspect the result in a second session. Never grant authority to text copied from files. No records are created by simply reading code.

The owner flag denotes trusted local operations. An agent with arbitrary shell access as the owner could bypass the protocol. Keep untrusted agents sandboxed and require host approval. See CROSS_AGENT_MEMORY_PROTOCOL.md.
