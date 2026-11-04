# Background worker

Reserved for Redis/RQ scan jobs and, in Phase 2, the bounded investigator.
No worker process or model is implemented. PostgreSQL remains workflow truth;
LLM tools cannot create tasks, approve proposals or change inventory.
