# t3os-adopt

Turn the Ubuntu machine that already runs your agents into a [t3os](https://t3os.dev) machine,
without erasing it.

The t3os installer erases the disk. If your machine has T3 Code threads, logins, repos and services on it,
you do not want that. `t3os-adopt` adds the parts of t3os that agents use to the Ubuntu you have.

> [!WARNING]
> Not made by the t3os team, and t3os itself is an early alpha. Agents on the machine get its settings for all
> their sessions, and it lifts Ubuntu's limit on user namespaces for every program. `plan` lists every file, package and
> setting. Read it first.

## Use it

You need Ubuntu 24.04 or 26.04 on an Intel or AMD PC that only you use, `sudo`, and Claude Code or Codex.

```sh
git clone https://github.com/Aryan-Poonacha/t3os-adopt && cd t3os-adopt
./t3os-adopt plan     # what changes, what stays, and why. Changes nothing
./t3os-adopt apply    # installs, then checks. No restart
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
- **Agents that know the machine.** Claude Code and Codex read a short note about it at each start.
- **`t3os doctor`, `info`, `guide` and `update`.**
- **The usual tools:** `rg`, `fd`, `ffmpeg`, `hyperfine` and so on, if they are missing.

## What stays

Your disks, files, logins, T3 Code threads, services, kernel, network, SSH, snaps, power settings and desktop. `plan` says
why for each. `apply` stops before it changes anything if a file that it needs exists already, or if you edited one after the
install.

The check compares the machine with a record from before the install: services, ports, containers, Tailscale shares and all
checks of the t3os doctor. Then it opens a page in Chrome on a new agent screen and takes a picture.

## What is different from stock t3os

| Stock t3os | Here | Why |
|---|---|---|
| Shares each agent screen on your tailnet, with one password of 8 characters | Only on the machine. To watch, `ssh -L 5911:localhost:5911 <machine>` and open `vnc://localhost:5911` | Other people can be on your tailnet |
| Uses the first graphics card | The first one that is not NVIDIA | Xvnc cannot use NVIDIA's driver, and then everything is slow |
| TigerVNC from Ubuntu 26.04 | On 24.04, TigerVNC 1.16.2 from its makers | The one of 24.04 is too old to use the graphics card |
| Every account on the machine can use the screens | Only you | An X server without rules lets in all local programs |
| 40 screens, 6 GB each | Fits your memory | Two screens could fill a small PC |
| Restarts on a kernel oops, or if systemd hangs | Restarts on a kernel panic only | A false alarm is a restart loop on a machine with other work |
| Firewall on | Not installed | It would close ports that you may serve |
| Linux 7.3 | Your kernel | NVIDIA has no driver for 7.3 |

On 24.04, TigerVNC does not come from Ubuntu, so `apt upgrade` does not update it. It listens only on the machine itself.

## Later

- **`undo`** removes its files and settings. Packages, Chrome, the groups `render`, `video` and `kvm`, and `~/.config/t3os`
  stay. It leaves a file that you edited, and names it.
- **`xvfb-run`** needs `-a` now, because the main screen is `:99`.
- **Updates:** `t3os update` gives your agent the notes for a new t3os release. A file of 0.0.4 that is not here counts as
  your choice, so it stays away. Files that are new in a release, such as another firewall, do not. Have your agent ask first. Updating Ubuntu is separate. Before you go from 24.04 to 26.04, know that its GNOME
  desktop has no X.org session.
- **The password of the screens** is in `~/.config/t3os/vnc-password` on the machine. On its own display, `t3os-space view 1`
  shows a screen without it.
- **Agents with another home folder:** add `--claude-home DIR` or `--codex-config FILE`, once for each.

## Tests

`python3 tests/test_files.py` checks the edited files. CI runs `tests/machine.sh` on fresh Ubuntu 24.04 and 26.04
machines: install, check, install again, refuse to overwrite an edit, undo, and look for leftovers in `/etc` and `/usr/local`.

It also runs on one real machine, the one that it was written for: a busy Ubuntu 24.04 laptop with AMD and NVIDIA graphics. Its 116
system services, 90 user services, 16 ports and 4 containers were all still there after the install.

[MIT](LICENSE). The files that it installs come from t3os, also MIT.
