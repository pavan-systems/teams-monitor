# Setup Guide

Step-by-step instructions to get Teams Monitor running.

## Prerequisites

- Python 3.10+
- An Azure AD tenant where you have admin access (for app registration)
- Microsoft 365 accounts on up to 4 tenants
- OpenClaw instance with cron capability
- `gh` CLI (for repo management)

## Step 1: Azure AD App Registration

### 1.1 Create the App

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory** → **App registrations**
3. Click **+ New registration**
4. Fill in:
   - **Name**: `Teams Monitor`
   - **Supported account types**: Select **"Accounts in any organizational directory (Any Azure AD directory - Multitenant)"**
   - **Redirect URI**: Leave blank
5. Click **Register**
6. Note the **Application (client) ID** — you'll need this

### 1.2 Configure Authentication

1. In your new app registration, go to **Authentication**
2. Click **+ Add a platform**
3. Select **Mobile and desktop applications**
4. Check the box for: `https://login.microsoftonline.com/common/oauth2/nativeclient`
5. Scroll down to **Advanced settings**
6. Set **Allow public client flows** to **Yes**
7. Click **Save**

> **Why public client?** Device code flow is designed for devices without a browser (or headless servers). It doesn't use a client secret — the user authenticates directly with Azure AD.

### 1.3 Set API Permissions

1. Go to **API permissions**
2. Click **+ Add a permission**
3. Select **Microsoft Graph**
4. Select **Delegated permissions**
5. Add each of these permissions:

| Permission | Category |
|-----------|----------|
| `Mail.Read` | Mail |
| `Mail.ReadBasic` | Mail |
| `Chat.Read` | Chat |
| `ChannelMessage.Read.All` | Channel Message |
| `Calendars.Read` | Calendars |
| `Tasks.Read` | Tasks |
| `User.Read` | User |
| `Presence.Read` | Presence |
| `offline_access` | (listed under Other) |

6. Click **Add permissions**

> **Do NOT click "Grant admin consent"** — this would only apply to your own tenant. For other tenants, users will consent individually during the device code flow.

### 1.4 Verify Configuration

Your app registration should show:
- **Supported account types**: Multitenant
- **Public client**: Yes
- **API permissions**: 9 delegated permissions listed (no admin consent granted indicators)
- **No certificates or secrets** (not needed for device code flow)

## Step 2: Project Setup

```bash
# Clone the repo
gh repo clone pavan-systems/teams-monitor
cd teams-monitor

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create config from example
cp config/config.example.json config/config.json
```

## Step 3: Configuration

Edit `config/config.json`:

```json
{
  "client_id": "YOUR-APP-CLIENT-ID-FROM-STEP-1",
  "authority": "https://login.microsoftonline.com/common",
  "scopes": [
    "Mail.Read",
    "Mail.ReadBasic",
    "Chat.Read",
    "ChannelMessage.Read.All",
    "Calendars.Read",
    "Tasks.Read",
    "User.Read",
    "Presence.Read",
    "offline_access"
  ],
  "accounts": [
    {
      "name": "Contoso",
      "email": "patrick@contoso.com",
      "tenant_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
    },
    {
      "name": "Fabrikam",
      "email": "patrick@fabrikam.com",
      "tenant_id": "yyyyyyyy-yyyy-yyyy-yyyy-yyyyyyyyyyyy"
    },
    {
      "name": "Woodgrove",
      "email": "patrick@woodgrove.com",
      "tenant_id": "zzzzzzzz-zzzz-zzzz-zzzz-zzzzzzzzzzzz"
    },
    {
      "name": "Tailspin",
      "email": "patrick@tailspin.com",
      "tenant_id": "wwwwwwww-wwww-wwww-wwww-wwwwwwwwwwww"
    }
  ],
  "schedule": {
    "runs_per_day": 4,
    "times_cet": ["07:00", "10:30", "14:00", "17:30"]
  },
  "output": {
    "canvas_enabled": true,
    "whatsapp_enabled": true,
    "whatsapp_target": "+32xxxxxxxxx"
  }
}
```

### Account Configuration Notes

- **name**: Friendly label used in dashboard account badges (e.g., `[Contoso]`)
- **email**: The UPN for this account — used for display only
- **tenant_id**: Found in Azure Portal → Azure AD → Overview → Tenant ID. Required for generating correct deep links for Teams messages

## Step 4: Initial Authentication

Run the device code flow for each account:

```bash
# Authenticate first account
python src/main.py --auth --account contoso

# Output:
# To sign in, use a web browser to open https://microsoft.com/devicelogin
# and enter the code: ABCD-EFGH
#
# Waiting for user authentication...
```

1. Open `https://microsoft.com/devicelogin` in your browser
2. Enter the code shown in the terminal
3. Sign in with the account for that tenant (e.g., `patrick@contoso.com`)
4. Review and accept the permissions
5. The script will confirm: `✅ Authentication successful for contoso`

**Repeat for each account:**

```bash
python src/main.py --auth --account fabrikam
python src/main.py --auth --account woodgrove
python src/main.py --auth --account tailspin
```

## Step 5: Verify Token Storage

After authenticating all accounts, verify tokens are stored:

```bash
ls tokens/
# contoso.json
# fabrikam.json
# woodgrove.json
# tailspin.json
```

Each file contains the MSAL token cache for that account. These files are in `.gitignore` and should never be committed.

## Step 6: Test First Run

```bash
# Run a manual collection + analysis
python src/main.py --run

# Expected output:
# [07:30:00] Starting Teams Monitor run...
# [07:30:01] ✅ contoso: 12 emails, 5 chats, 3 channel messages, 2 events, 1 task
# [07:30:03] ✅ fabrikam: 8 emails, 2 chats, 0 channel messages, 1 event, 0 tasks
# [07:30:04] ✅ woodgrove: 3 emails, 1 chat, 7 channel messages, 0 events, 0 tasks
# [07:30:05] ✅ tailspin: 5 emails, 0 chats, 2 channel messages, 3 events, 0 tasks
# [07:30:06] 🧠 Analyzing 53 items...
# [07:30:12] 📋 Generated 8 to-dos: 2 🔴, 3 🟡, 3 🟢
# [07:30:13] 🖥️ Canvas dashboard updated
# [07:30:14] 📱 WhatsApp digest sent
# [07:30:14] ✅ Run complete
```

## Step 7: Configure Cron Schedule

Set up OpenClaw cron jobs for automated runs:

```
# 4x daily at 07:00, 10:30, 14:00, 17:30 CET
openclaw cron add --schedule "0 7 * * *" --tz "Europe/Brussels" --command "cd /path/to/teams-monitor && python src/main.py --run"
openclaw cron add --schedule "30 10 * * *" --tz "Europe/Brussels" --command "cd /path/to/teams-monitor && python src/main.py --run"
openclaw cron add --schedule "0 14 * * *" --tz "Europe/Brussels" --command "cd /path/to/teams-monitor && python src/main.py --run"
openclaw cron add --schedule "30 17 * * *" --tz "Europe/Brussels" --command "cd /path/to/teams-monitor && python src/main.py --run"
```

## Troubleshooting

### "AADSTS65001: The user or administrator has not consented"

The user hasn't consented to the permissions yet. Re-run the auth flow:

```bash
python src/main.py --auth --account <name>
```

Make sure to **accept all permissions** when prompted in the browser.

### "AADSTS50076: MFA required"

The tenant requires MFA. The device code flow supports MFA — after entering the code at `microsoft.com/devicelogin`, you'll be prompted for MFA as usual.

### "AADSTS700016: Application not found"

The `client_id` in your config doesn't match the Azure AD app registration. Double-check the Application (client) ID in Azure Portal.

### "Refresh token expired"

The refresh token hasn't been used in 90 days. Re-authenticate:

```bash
python src/main.py --auth --account <name>
```

### "403 Forbidden on channel messages"

The authenticated user is not a member of that team/channel. `ChannelMessage.Read.All` only works for teams the user belongs to.

### "Rate limited (429)"

Shouldn't happen with 4 runs/day, but if it does, the script automatically backs off using the `Retry-After` header.

### Canvas dashboard not updating

Check that the Canvas HTML file is being written to the correct path. Verify with:

```bash
python src/main.py --run --verbose
```
