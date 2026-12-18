# Kyos Bot
# LEAKED BY FRXSTY
Kyos is a Discord bot built with `discord.py` and MongoDB. It includes moderation,
anti-raid and anti-nuke protection, server configuration, economy, music,
levelling, reminders, utilities, and other community features.

This is not their newest bot but the original bot that was made by Kapo. I am leaking this as i belive they have ruined the bot and dont deserve it and should not make money off it and no one should spend money on their bot buying their open source as this one has all the essential features.


The repository also loads Jishaku (`jsk`) for owner-only debugging and
administration. Jishaku can execute arbitrary Python and shell commands, so it
must only be available to trusted bot owners.

## Requirements

- Windows 10/11, Linux, or another platform supported by Python
- Python 3.11 or newer
- A Discord application and bot token
- MongoDB or MongoDB Atlas
- `pip` and `venv`
- FFmpeg for music playback
- Optional API credentials for weather, Last.fm, Top.gg, and GitHub integrations

## Installation

### 1. Clone or download the project

```bash
git clone https://github.com/nexorainquiries/Kyos-bot-open-source](https://github.com/nexorainquiries/Kyos-discord-bot-open-source
cd kyos.bot
```

If the project is already downloaded, open a terminal in the folder containing
`kyos.py`.

### 2. Create a virtual environment

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Install FFmpeg separately and ensure `ffmpeg` is available on `PATH`.

### 4. Create a Discord bot

1. Create an application in the Discord Developer Portal.
2. Add a bot user and copy its token.
3. Enable **Server Members Intent**, **Message Content Intent**, and **Presence
   Intent** under the bot's Privileged Gateway Intents.
4. Invite the bot with the permissions required by the features you use,
   including reading messages, sending messages, embedding links, managing
   roles, moderating members, and managing channels.

Never paste a bot token into source files, commits, screenshots, logs, or
support messages.

### 5. Configure environment variables

Create a `.env` file in the project root:

```dotenv
BOT_TOKEN=replace-with-your-discord-bot-token
uri=replace-with-your-mongodb-uri

# Optional integrations
dbl_token=
TOPGG=
LASTFM_TOKEN=
WEATHER_API=
GITHUB_TOKEN=
```

| Variable | Required | Purpose |
| --- | --- | --- |
| `BOT_TOKEN` | Yes | Authenticates the Discord bot |
| `uri` | Yes | MongoDB connection URI used by the bot and cogs |
| `dbl_token` | Optional | Top.gg bot-list API client token |
| `TOPGG` | Optional | Alternative Top.gg integration token |
| `LASTFM_TOKEN` | Optional | Enables Last.fm API features |
| `WEATHER_API` | Optional | Enables weather lookups |
| `GITHUB_TOKEN` | Optional | Enables GitHub-related owner commands |

The repository's `.gitignore` excludes `.env`, but verify that it is not tracked
before committing. Rotate every credential that was ever committed or shared.

### 6. Configure owners and local paths

The bot's owner IDs are currently hard-coded in `kyos.py` and related cogs.
Replace them with the Discord user IDs of the people who should be trusted with
owner commands and Jishaku. Also review owner commands that contain absolute
paths, especially repository-management commands, and change them to paths that
exist on your machine.

### 7. Start the bot

```bash
python kyos.py
```

On startup, the bot:

- loads every `.py` file in `cogs/`
- loads Jishaku
- connects to MongoDB
- starts the configured background tasks
- connects to Discord with three shards

If a cog fails to load, the error is printed in the terminal. Fix that error
before relying on the affected feature.

## Jishaku (`jsk`) commands

Jishaku 2.6.0 is loaded by `kyos.py`. The command prefix is `jsk`, with `jishaku`
also accepted as the long form. These commands are intended for bot owners only.

The bot sets `JISHAKU_HIDE=True`, so Jishaku commands may not appear in ordinary
help output. They remain available to authorized owners.

| Command | What it does |
| --- | --- |
| `jsk` | Opens the Jishaku command group and reports basic status/help information |
| `jsk py <code>` | Evaluates Python code in the bot process and displays the result |
| `jsk python <code>` | Alias for `jsk py` |
| `jsk py_inspect <expression>` | Inspects a Python object, including its type and attributes |
| `jsk dis <code>` | Compiles and disassembles Python bytecode |
| `jsk ast <code>` | Parses Python code and displays its abstract syntax tree |
| `jsk shell <command>` | Runs a shell command and streams its output |
| `jsk sh <command>` | Alias for `jsk shell` |
| `jsk load <extension...>` | Loads one or more Discord.py extensions or cogs |
| `jsk unload <extension...>` | Unloads one or more loaded extensions or cogs |
| `jsk reload <extension...>` | Reloads one or more extensions, preserving the bot process |
| `jsk retain` | Toggles whether Python REPL sessions remain active between invocations |
| `jsk cancel` | Cancels an active or long-running Jishaku task |
| `jsk debug <command>` | Runs a bot command while capturing detailed traceback information |
| `jsk repeat <count> <command>` | Runs a bot command repeatedly |
| `jsk git <arguments>` | Runs Git with the supplied arguments |
| `jsk sudo <target> <command>` | Replays a command using an alternate user, channel, or guild context |
| `jsk perm <permission>` | Displays permission-related diagnostics for the current context |
| `jsk voice` | Shows voice-related Jishaku controls and diagnostics |
| `jsk invite` | Generates a bot invite URL using the bot's application information |
| `jsk sql <query>` | Runs a SQL-style diagnostic query where supported by the loaded Jishaku integration |
| `jsk exec <code>` | Executes supplied code in the Jishaku execution environment |
| `jsk cache` | Displays or manages Jishaku's cached execution state |
| `jsk help [command]` | Shows Jishaku command help and usage |

### Jishaku safety notes

- `jsk py`, `jsk shell`, `jsk exec`, and `jsk sudo` can modify the host or access
  environment secrets.
- Never run Jishaku commands in a public channel.
- Do not paste command output containing tokens, database URIs, cookies, or
  personal data.
- Restrict bot ownership to accounts with strong authentication.
- Run the bot with the lowest necessary operating-system permissions.
- Use a disposable development bot and database when testing commands.

## Command groups

The bot's normal command groups are registered from `cogs/`. Use the bot's
configured prefix followed by a command name. Several command groups also have
aliases; use `help` or the command's own usage text when available.

Major command areas include:

- `afk`, `thread`, and presence-related utilities
- `antinuke`, `antiraid`, and server protection
- `autorole`, `reactionrole`, and role automation
- `birthday`, `reminder`, `scheduling`, and bump reminders
- `boost`, `greeting`, and welcome/boost messages
- `economy`, `games`, `fitness`, and profile/levelling systems
- `moderation`, `jail`, `mute`, `ban`, `kick`, and logging
- `music`, voice-master, and playlist controls
- `notes`, `snipe`, name history, and server history
- `filter`, autoresponder, and message automation
- `analytics`, statistics, and server insights
- `owner`, developer, and bot administration

Run `jsk reload cogs.<name>` after editing a cog to reload it without restarting
the whole bot.

## Security and leaked data

Do not add credentials, private messages, personal information, databases,
tokens, or copied "leaked" files to this repository. If credentials were exposed:

1. Revoke and rotate the affected tokens immediately.
2. Replace MongoDB credentials and restrict database network access.
3. Remove the data from the repository and rewrite history if it was committed.
4. Check logs and provider dashboards for unauthorized use.
5. Report the incident through the affected service's official channel.

This README does not reproduce alleged leak contents or make unsupported claims
about who leaked any files. A security report should identify exact evidence,
affected systems, and remediation steps instead of publishing private data.

## Troubleshooting

### `ModuleNotFoundError`

Activate the virtual environment and run:

```bash
python -m pip install -r requirements.txt
```

### MongoDB connection failures

- Confirm that `uri` is valid and has no accidental whitespace.
- Allow the bot host's IP address in MongoDB Atlas.
- Confirm that the database user has the required permissions.
- Check that the MongoDB service is running.

### The bot does not connect

- Confirm `BOT_TOKEN` is the current token for the intended application.
- Verify privileged intents in the Discord Developer Portal.
- Confirm the bot is invited to the server.
- Check the terminal and `discord.log` for the exact Discord API error.

### A cog does not load

Read the exception printed during startup, then reload the cog after correcting
the issue:

```text
jsk reload cogs.<cog-name>
```

### Jishaku commands are unavailable

- Confirm `jishaku==2.6.0` is installed.
- Confirm the account is listed as a bot owner.
- Confirm Jishaku loaded successfully at startup.
- Use `jishaku` as the command prefix if `jsk` was disabled by a package
  configuration change.

## Development

Keep secrets in `.env`, use a separate development database, and run syntax
checks before committing:

```bash
python -m compileall .
```

Do not commit generated caches, logs, temporary images, `.env`, or credentials.
