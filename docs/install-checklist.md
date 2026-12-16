# Install checklist

For the person setting up the friend's Mac, not for the friend. Do the steps in order. Have `docs/install-session-runbook.md` open from step 6 on: its first checks happen during `/welcome`.

## 1. Install the Claude desktop app and sign in

- Download the Claude desktop app for macOS from https://claude.com/download and drag it to Applications.
- Open it and sign in with the friend's Claude account. `/welcome` asks which plan they're on, so there's nothing to note here.
- Open the **Code** tab once so it finishes its first-run setup.

## 2. Install Xcode and Node.js LTS

- **Xcode:** install it from the Mac App Store, open it once, accept the license and let it install its components. It brings the version control tools the workspace needs, and it's what native Mac tools are built with.
- **Node.js LTS:** download the macOS installer (`.pkg`) marked LTS from https://nodejs.org and run it. Web tools that need packages use it.
- Check both in Terminal:

  ```
  git --version
  node --version
  npm --version
  ```

  Each prints a version. If `git` offers to install command line tools instead, Xcode isn't finished installing yet.

## 3. Turn extra usage off

- In the friend's Claude account, open **Settings > Usage**.
- In **Usage credits**, turn the toggle off, so nothing is billed beyond the plan.

## 4. Install the plugin from Terminal

The Code tab doesn't take `/plugin`, and its plugin manager may install through the Claude account, which rejects the pack's helper commands. Install on the Mac from Terminal instead:

1. Install Claude Code for the command line (https://code.claude.com/docs/en/setup.md).
2. Run:

   ```
   claude plugin marketplace add Scrappy-Poet-LLC/astelier
   claude plugin install astelier@astelier-marketplace
   ```

   Choose your user account as the scope if asked. The desktop app reads the same plugins.

Don't use the Code tab's **+ > Add plugins** route for this pack: it may install the account's copy (`astelier@synced`), which can't run the pack's helpers.

**Updates:** desktop sessions don't update plugins on their own. `/welcome` sets `FORCE_AUTOUPDATE_PLUGINS=1` in the friend's settings to ask Claude Code to update anyway; that's untested in the desktop app, and the runbook checks it a day after install (check 8). Until it's confirmed, update from Terminal, then start a new session:

```
claude plugin marketplace update astelier-marketplace
claude plugin update astelier@astelier-marketplace
```

## 5. Pick the workspace folder, with the friend

- Together, create a new folder for all their tools, named whatever they like, outside Desktop, Documents and anything else iCloud syncs (for example in their home folder: in Finder, **Go > Home**, then **File > New Folder**). If they already keep their tools in a folder outside iCloud, use that one instead: `/welcome` adopts it and keeps everything in it where it is.
- Setup makes the layout inside it: new tools go in a `Tools` folder, and a subfolder named `My Astelier` becomes their Obsidian vault, holding their research and design guidelines. Tool source is never inside the vault.
- In the Code tab, click the project folder control next to the environment selector and choose the workspace folder (not `My Astelier`). Every session from now on opens at this folder.
- Nothing in this folder is backed up off the Mac until it's pushed somewhere. That's an accepted cost of keeping it out of iCloud.
- Once `/welcome` has set the workspace up, the pack won't use any other folder. To move it later, follow "Moving the workspace later" in `docs/install-session-runbook.md`.

## 6. The friend types `/welcome`

Start a new Code tab session at the workspace folder. Before the friend types anything, choose **Auto** in the mode control next to the prompt box: the setup turns Auto on for later sessions, but this first session starts in whatever mode the app opened with, and in another mode every file the setup writes would ask for permission. Then the friend types `/welcome` and answers the questions; if bare `/welcome` doesn't start the setup, pick `/astelier:welcome` from the `/` menu instead. Before it asks anything, Claude says the friend will be asked to let it set things up; they press **Allow**. In a session where the start-up check didn't run, a single permission prompt for the status helper may come first; press **Allow** on that too. Then carry on with `docs/install-session-runbook.md`.

Also check that the pack's helpers are on the session's command path: ask Claude to run `command -v astelier-status`. It prints a path under `~/.claude/plugins/cache/`. If it prints nothing, the plugin was installed some other way: reinstall it from Terminal (step 4).

## 7. Open the vault in Obsidian (if they use it)

If the friend uses Obsidian for notes, open Obsidian, choose **Open folder as vault** and pick the `My Astelier` folder inside the workspace (not the workspace itself). There's no way to add a vault from outside Obsidian. Renaming the vault in Obsidian later renames only that subfolder, and the pack follows it. `/welcome` mentions this at most in its last line and never waits for it.
