"""
Authentication module — MSAL-based token management for multi-tenant Graph API access.

Handles two OAuth2 flows:

1. **Device Code Flow** (initial setup, once per account):
   - Initiates device code request to Azure AD /common endpoint
   - Displays user code + verification URL
   - Polls for completion (user signs in at microsoft.com/devicelogin)
   - Stores resulting access token + refresh token in MSAL token cache
   - Works across tenants: /common authority routes to user's home tenant

2. **Refresh Token Flow** (automated, every run):
   - Loads MSAL token cache from disk (tokens/{account_name}.json)
   - Calls acquire_token_silent() — MSAL handles refresh automatically
   - If silent acquisition fails → token expired → trigger WhatsApp alert
   - New refresh token replaces old one (rolling window, ~90 day lifetime)

Token storage:
   - Each account has its own MSAL serialized token cache file
   - Stored in tokens/ directory (git-ignored)
   - Contains: access token, refresh token, ID token, account metadata
   - MSAL handles token refresh internally when acquire_token_silent is called

Multi-tenant notes:
   - App is registered as multi-tenant in one Azure AD tenant
   - Authority is always https://login.microsoftonline.com/common
   - User consent happens per-tenant during device code flow
   - No admin consent needed — all scopes are user-consentable

Key functions (to implement):
   - get_token(account_name: str) -> str: Get valid access token (refresh if needed)
   - device_code_auth(account_name: str) -> bool: Interactive device code flow
   - is_token_valid(account_name: str) -> bool: Check if token can be refreshed
   - alert_token_expired(account_name: str): Send WhatsApp alert for re-auth
"""
