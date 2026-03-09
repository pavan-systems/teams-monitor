"""
Configuration management — Loads and validates config/config.json.

Configuration includes:
   - client_id: Azure AD app registration application ID
   - authority: OAuth2 authority URL (https://login.microsoftonline.com/common)
   - scopes: List of delegated Graph API permissions
   - accounts: List of M365 accounts with name, email, tenant_id
   - schedule: Cron timing configuration
   - output: Canvas and WhatsApp delivery settings

Paths:
   - Config file: config/config.json (git-ignored, user creates from example)
   - Example file: config/config.example.json (committed, template)
   - Token directory: tokens/ (git-ignored, created automatically)
   - State directory: data/ (git-ignored, created automatically)

Key functions (to implement):
   - load_config() -> dict: Load and validate config.json
   - get_account(name: str) -> dict: Get account config by name
   - get_token_path(account_name: str) -> Path: Path to token cache file
   - validate_config(config: dict) -> bool: Validate required fields
"""
