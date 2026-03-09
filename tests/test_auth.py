"""
Tests for authentication module.

Planned tests:
- test_device_code_flow_initiation: Verify device code request is sent correctly
- test_token_cache_save_load: Verify token cache serialization round-trip
- test_refresh_token_success: Mock successful token refresh
- test_refresh_token_expired: Mock expired refresh token → alert triggered
- test_multi_tenant_authority: Verify /common authority is used for all accounts
- test_scopes_match_config: Verify requested scopes match config.json
"""
