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

## 4. Add the marketplace and install the plugin

In a Code tab session (any folder), type:

```
/plugin marketplace add Scrappy-Poet-LLC/astelier
/plugin install astelier@astelier-marketplace
```

Choose your user account as the scope if asked.

- If the Code tab doesn't take `/plugin`, use its plugin manager instead: click **+** next to the prompt box, then **Add plugins** (or **Plugins > Browse plugins**), add the marketplace `Scrappy-Poet-LLC/astelier`, and install `astelier` for your user account.
- If neither works, use Terminal: install Claude Code (https://code.claude.com/docs/en/setup.md), then run `claude plugin marketplace add Scrappy-Poet-LLC/astelier` and `claude plugin install astelier@astelier-marketplace`. The desktop app reads the same plugins.

**Automatic updates:** third-party marketplaces don't update on their own unless turned on. `/welcome` turns them on for this marketplace when it writes the friend's settings. After step 6, check that the marketplace shows auto-update on (`/plugin` > **Marketplaces**, or the plugin manager); if it doesn't, turn it on there.

## 5. Pick the workspace folder, with the friend

- Together, create a new folder for all their tools named `My Astelier` in their home folder (`~/My Astelier`; in Finder: **Go > Home**, then **File > New Folder**). It must be outside Desktop, Documents and anything else iCloud syncs. The workspace doubles as an Obsidian vault, and Obsidian names a vault after its folder. If they already keep their tools in a folder outside iCloud, use that one instead: `/welcome` adopts it, keeps everything in it, and the vault keeps that folder's name.
- In the Code tab, click the project folder control next to the environment selector and choose that folder. Every session from now on opens at this folder.
- Nothing in this folder is backed up off the Mac until it's pushed somewhere. That's an accepted cost of keeping it out of iCloud.
- Once `/welcome` has set the workspace up, the pack won't use any other folder. To move it later, follow "Moving the workspace later" in `docs/install-session-runbook.md`.

## 6. The friend types `/welcome`

Start a new Code tab session at the workspace folder. Before the friend types anything, choose **Auto** in the mode picker next to the prompt box: the setup turns Auto on for later sessions, but this first session starts in whatever mode the app opened with, and in another mode every file the setup writes would ask for permission. Then the friend types `/welcome` and answers the questions. Before it asks anything, Claude says the friend will be asked to let it set things up; they press **Allow**. In a session where the start-up check didn't run, a single permission prompt for the status helper may come first; press **Allow** on that too. Then carry on with `docs/install-session-runbook.md`.

## 7. Open the workspace in Obsidian (if they use it)

If the friend uses Obsidian for notes, open Obsidian, choose **Open folder as vault** and pick the workspace folder (`~/My Astelier`). There's no way to add a vault from outside Obsidian, and the pack doesn't touch Obsidian's own app files. `/welcome` mentions this at most in its last line and never waits for it.
