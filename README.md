# t3os-adopt

Turn the Ubuntu machine that already runs your agents into a [t3os](https://t3os.dev) machine,
without erasing it.

The t3os installer erases the disk. If your machine has T3 Code threads, logins, repos and services on it,
you do not want that. `t3os-adopt` adds t3os 0.0.6 to the Ubuntu you have.

> [!WARNING]
> Not made by the t3os team, and t3os itself is an early alpha. Agents on the machine get its settings for all
> their sessions, and it lifts Ubuntu's limit on user namespaces for every program. `plan` lists every file, package and
> setting. Read it first.

## Use it

You need Ubuntu 24.04 or 26.04 on an Intel or AMD PC that only you use, `sudo`, and Claude Code or Codex.

```sh
git clone https://github.com/Aryan-Poonacha/t3os-adopt && cd t3os-adopt
./t3os-adopt plan     # what changes, what stays, and why. Changes nothing
./t3os-adopt apply    # installs, then checks. Nothing restarts but its own screens
./t3os-adopt undo     # takes it off again
```

Or paste this to an agent on the machine:

```text
Move this machine to t3os in place. Clone https://github.com/Aryan-Poonacha/t3os-adopt, read its README, run
`./t3os-adopt plan` and show me the result. When I say go, run `./t3os-adopt apply` and fix what its check reports.
```

`apply` can run again at any time. `./t3os-adopt check` repeats the check.

![An agent's private screen, with Chrome open and the t3os bar](docs/screen.png)

## What you get

- **A private screen for each agent.** Agents open Chrome or your app, click, type and take screenshots, and do not
  get in the way of each other or of your own desktop.
- **Working browser sandboxes** for Chrome, Electron and Playwright, without `--no-sandbox`.
- **Agents that know the machine.** Claude Code and Codex read a short note about it at each start. `--notes FILE` adds
  your own facts.
- **`t3os doctor`, `info`, `guide` and `update`.**
- **Higher limits** for open files and file watchers. If `/tmp` is in memory, it moves to the disk. If `ssh machine command`
  does not find the tools in your home folder, a line in `~/.bashrc` repairs that. Your user services keep running after you
  log out.

## Your choices

Some parts of t3os are right for a spare PC and wrong for a laptop or a server with other work. `apply` looks at the machine
and picks a default. `--with NAME` and `--without NAME` change it, and the choice stays for later runs.
`--with all` comes closest to stock t3os.

| Name | What it does | Default |
|---|---|---|
| `tools` | delta, lazygit, tig, just, tokei, cloc, yt-dlp, Go and Rust, if missing. Node, Bun and pnpm only if you have no Node | on |
| `updates` | Chrome, the GitHub CLI and Tailscale each day. Claude Code and Codex each hour, unless you pinned or wrapped them. An agent tells you about a new t3os | on |
| `always-on` | Never sleeps, full CPU speed, no Wi-Fi power saving, charging stops at 80% | on without a battery |
| `watchdog` | Restarts after a kernel error, or if the system hangs for 30 seconds | off: a false alarm restarts your other work |
| `firewall` | The internet reaches only SSH and Tailscale | off: it closes ports that you may serve |
| `tailnet` | Shares the agent screens on your tailnet, to watch from another device | off: one password of 8 characters opens them all |
| `sudo` | `sudo` without a password | off, but agents get stuck without it |

## What never changes

| Part of stock t3os | Why it is not here |
|---|---|
| Disk layout | It erases the disk |
| Linux 7.3 | It comes from another Ubuntu release, and NVIDIA has no driver for it |
| Network, hostname, clock, network watchdog | Yours work. The watchdog runs `netplan apply`, which can cut off a network that it did not set up |
| SSH settings and host keys | Your other devices trust the keys, and turning passwords off can lock you out |
| No snap, dark theme | Your own apps need the one and would get the other |
| T3 Code, Claude Code, Codex and OpenCode installers | You have the ones that you want |

These work differently here:

| Stock t3os | Here | Why |
|---|---|---|
| The first graphics card | The first one that is not NVIDIA | Xvnc cannot use NVIDIA's driver, and then everything is slow |
| TigerVNC from Ubuntu 26.04 | On 24.04, TigerVNC 1.16.2 from its makers | The one of 24.04 is too old to use the graphics card |
| Every account on the machine can use the screens | Only you | An X server without rules lets in all local programs |
| 40 screens, 6 GB each | Fits your memory | Two screens could fill a small PC |
| An agent uses the display that it inherits | Its own screen, not your desktop | You may start agents from a desktop |

On 24.04, TigerVNC does not come from Ubuntu, so `apt upgrade` does not update it. It listens only on the machine itself.

## Later

- **A new t3os:** `git pull`, then `./t3os-adopt apply`. `t3os update` says the same to your agent. Do not follow the update
  steps of t3os itself, because they would replace the files that this tool changed. If agents have screens open, those keep
  the old version until you restart the screen service, and `apply` says how.
- **To watch a screen** from another device, `ssh -L 5911:localhost:5911 <machine>` and open `vnc://localhost:5911`. The
  password is in `~/.config/t3os/vnc-password` on the machine. On its own display, `t3os-space view 1` needs none.
- **The browser on an agent screen** starts signed out, as on stock t3os. Extensions that a Chrome policy installs work there,
  but their welcome tabs can cover the first page: `ctrl+1` goes back to it. 1Password signs in through its desktop app if you link
  `~/.config/google-chrome/NativeMessagingHosts/com.1password.1password.json` into `/etc/opt/chrome/native-messaging-hosts/`.
  Every agent with a screen can then use your unlocked vault.
- **`undo`** takes back its files, settings and choices. Packages, Chrome, the command-line tools, the groups `render`, `video`
  and `kvm`, and `~/.config/t3os` stay. It leaves a file that you edited, and names it.
- **`xvfb-run`** needs `-a` now, because the main screen is `:99`.
- **Agents with another home folder:** add `--claude-home DIR` or `--codex-config FILE`, once for each.
- **From 24.04 to 26.04** is separate. Its GNOME desktop has no X.org session.

## Tests

`apply` compares the machine with a record from right before it: services, ports, containers, Tailscale shares and the checks of
the t3os doctor. Then it opens a page in Chrome on a new agent screen and takes a picture.

`python3 tests/test_files.py` checks the edited files. CI runs `tests/machine.sh` on fresh Ubuntu 24.04 and 26.04
machines: install the first release of this tool, update to this one, turn every choice on and off, refuse to overwrite an
edit, undo, and look for leftovers. The `tailnet` choice is not in that test. The tool also runs on a busy Ubuntu 24.04 laptop
with AMD and NVIDIA graphics.

[MIT](LICENSE). The files that it installs come from t3os, also MIT.
