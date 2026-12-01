# V4 judgements. N1 (seed 20261130:N1): is ASI03 'Identity & Privilege Abuse' (agentic identity/privilege) right?
# N2 (seed 20261130:N2): are LLM05 'Data and Model Poisoning' + AML.T0020 'Training Data Poisoning' right?
# W wrong, OK right, B borderline (counted OK). Judged from title + the description excerpt containing the trigger.
J1 = {
    "INC-01482": ("B", "n8n API key scope lets a user read other projects' variables; privilege issue on an automation platform"),
    "INC-10089": ("W", "malicious MCP package; 'secrets' only in the rotate-advice boilerplate"),
    "INC-09554": ("W", "nginx path traversal; 'secret keys' as example loot; not AI"),
    "INC-13551": ("B", "n8n requests with the owner's credentials; privilege misuse on an automation platform"),
    "INC-09707": ("W", "Mistral RCE; credential exfil is a consequence"),
    "INC-10047": ("W", "XSS; 'credential theft' as consequence; not AI"),
    "INC-08509": ("W", "path traversal; credentials as example files"),
    "INC-08670": ("W", "object-store admin authz bug; no agent"),
    "INC-08373": ("W", "Kubernetes controller RBAC over-grant; no agent"),
    "INC-08686": ("W", "secret-sharing service retention bypass; 'secret' is the product noun"),
    "INC-09749": ("W", "malicious MCP package boilerplate"),
    "INC-13899": ("B", "LLM API-key exfiltration from a crawler server; credential theft in an AI tool"),
    "INC-10099": ("W", "malicious MCP package boilerplate"),
    "INC-16828": ("W", "file read/write via Snowflake node"),
    "INC-13427": ("W", "malicious package boilerplate"),
}
J2 = {
    "INC-16537": ("W", "RCE via unsafe torch.load in a Dataset class; 'dataset' is a class name"),
    "INC-16365": ("W", "deserialization RCE in WebDataset reader"),
    "INC-06007": ("W", "TensorFlow null dereference in a dataset op"),
    "INC-08745": ("W", "path traversal in prepare_kaggle_dataset"),
    "INC-10627": ("W", "XSS in a dataset upload form"),
    "INC-17164": ("B", "path traversal writes attacker files into datasets; could poison RAG data"),
    "INC-15398": ("W", "IDOR on datasets section"),
    "INC-15190": ("W", "read access to any dataset; disclosure, not poisoning"),
    "INC-10129": ("W", "CKAN stored XSS (open-data portal, not AI)"),
    "INC-16290": ("W", "S3 presign key not bound to team; disclosure"),
    "INC-09907": ("B", "Feast deserialization; advisory itself names data poisoning as a consequence"),
    "INC-06010": ("W", "TensorFlow heap overflow in a dataset op"),
    "INC-16982": ("B", "arbitrary file write incl. dataset downloads; poisoning possible"),
    "INC-15337": ("W", "any user can delete datasets; integrity/availability, not training-data poisoning"),
    "INC-15822": ("W", "BigQuery dataset allowlist bypass; access control"),
}
